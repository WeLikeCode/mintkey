package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/netip"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	vaultv1 "github.com/mintkey/mintkey/packages/go/vault/v1"
	"github.com/mintkey/mintkey/services/proxy-plugin/internal/cache"
	"github.com/mintkey/mintkey/services/proxy-plugin/internal/credential"
	"github.com/mintkey/mintkey/services/proxy-plugin/internal/egress"
	"github.com/mintkey/mintkey/services/proxy-plugin/internal/vault"
	"google.golang.org/grpc"
)

// useProductionUpstreamGuard restores the production address check for one test
// and installs the given lookup and dial stubs; everything is restored on exit.
func useProductionUpstreamGuard(
	t *testing.T,
	lookup func(ctx context.Context, host string) ([]netip.Addr, error),
	dial func(ctx context.Context, network, addr string) (net.Conn, error),
) {
	t.Helper()
	oldBlocked, oldLookup, oldDial := upstreamAddrBlocked, upstreamLookup, upstreamDial
	t.Cleanup(func() { upstreamAddrBlocked, upstreamLookup, upstreamDial = oldBlocked, oldLookup, oldDial })
	upstreamAddrBlocked = isBlockedUpstreamAddr
	if lookup != nil {
		upstreamLookup = lookup
	}
	if dial != nil {
		upstreamDial = dial
	}
}

func TestGuardedUpstreamDial(t *testing.T) {
	stubDNS := map[string][]netip.Addr{
		"mixed.example":   {netip.MustParseAddr("8.8.8.8"), netip.MustParseAddr("127.0.0.1")},
		"public.example":  {netip.MustParseAddr("93.184.216.34")},
		"private.example": {netip.MustParseAddr("10.213.1.5")},
	}
	cases := []struct {
		name     string
		host     string
		wantDial string // "" means the dial must be refused
	}{
		{"loopback v4", "127.0.0.1", ""},
		{"loopback v4 other", "127.1.2.3", ""},
		{"loopback v6", "::1", ""},
		{"v4-mapped loopback", "::ffff:127.0.0.1", ""},
		{"link-local v4", "169.254.169.254", ""},
		{"link-local v6", "fe80::1", ""},
		{"unspecified v4", "0.0.0.0", ""},
		{"unspecified v6", "::", ""},
		{"multicast v4", "224.0.0.1", ""},
		{"multicast v6", "ff02::1", ""},
		{"reserved", "240.0.0.1", ""},
		{"hostname with one blocked answer", "mixed.example", ""},
		{"rfc1918 10/8", "10.213.1.5", "10.213.1.5:8443"},
		{"rfc1918 172.16/12", "172.20.0.3", "172.20.0.3:8443"},
		{"rfc1918 192.168/16", "192.168.1.10", "192.168.1.10:8443"},
		{"ula", "fd00::1", "[fd00::1]:8443"},
		{"orbstack host gateway", "0.250.250.254", "0.250.250.254:8443"},
		{"public literal", "93.184.216.34", "93.184.216.34:8443"},
		{"public hostname dials the vetted ip", "public.example", "93.184.216.34:8443"},
		{"private hostname dials the vetted ip", "private.example", "10.213.1.5:8443"},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			var dialed []string
			useProductionUpstreamGuard(t,
				func(_ context.Context, host string) ([]netip.Addr, error) {
					ips, ok := stubDNS[host]
					if !ok {
						return nil, fmt.Errorf("stub resolver: unknown host %q", host)
					}
					return ips, nil
				},
				func(_ context.Context, _, addr string) (net.Conn, error) {
					dialed = append(dialed, addr)
					c, _ := net.Pipe()
					return c, nil
				})

			conn, err := guardedUpstreamDial(context.Background(), "tcp", net.JoinHostPort(tc.host, "8443"))
			if tc.wantDial == "" {
				if !errors.Is(err, errUpstreamAddrRefused) {
					t.Fatalf("err = %v, want errUpstreamAddrRefused", err)
				}
				if len(dialed) != 0 {
					t.Fatalf("dialed %v for a refused address", dialed)
				}
				if strings.Contains(err.Error(), tc.host) {
					t.Fatalf("refusal error %q names the host", err)
				}
				return
			}
			if err != nil {
				t.Fatalf("unexpected error: %v", err)
			}
			_ = conn.Close()
			if len(dialed) != 1 || dialed[0] != tc.wantDial {
				t.Fatalf("dialed %v, want exactly [%s]", dialed, tc.wantDial)
			}
		})
	}
}

// startRecordingUpstream starts a loopback httptest server that counts requests.
func startRecordingUpstream(t *testing.T) (*httptest.Server, *atomic.Int32) {
	t.Helper()
	var hits atomic.Int32
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		hits.Add(1)
		w.WriteHeader(http.StatusOK)
	}))
	t.Cleanup(srv.Close)
	return srv, &hits
}

// fakeVault answers every GetCredential with a fixed response.
type fakeVault struct {
	vaultv1.UnimplementedVaultAdapterServer
	resp *vaultv1.GetCredentialResponse
}

func (f *fakeVault) GetCredential(context.Context, *vaultv1.GetCredentialRequest) (*vaultv1.GetCredentialResponse, error) {
	return f.resp, nil
}

// handlerWithVault returns a handler whose vault client talks to an in-process
// fake that serves resp, and a valid bearer token for testSvcUUIDA.
func handlerWithVault(t *testing.T, resp *vaultv1.GetCredentialResponse) (*proxyHandler, string) {
	t.Helper()
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen: %v", err)
	}
	srv := grpc.NewServer()
	vaultv1.RegisterVaultAdapterServer(srv, &fakeVault{resp: resp})
	go func() { _ = srv.Serve(lis) }()
	t.Cleanup(srv.Stop)

	h := testHandler()
	vc := vault.NewClient(lis.Addr().String(), "tok", "id")
	t.Cleanup(func() { _ = vc.Close() })
	h.vaultClient = vc
	token, pub := buildTestJWT(t, testSvcUUIDA)
	h.pubKeys["testkey"] = pub
	return h, token
}

// Each case drives ServeHTTP through the vault lookup to a different forwarding
// path. With the production check active, an upstream registered at a loopback
// address answers 502, is audited as proxy.error, and receives no request.
func TestUpstreamAtLoopbackIsRefusedWith502(t *testing.T) {
	cases := []struct {
		name string
		resp func(target string) *vaultv1.GetCredentialResponse
	}{
		{"header credential", func(target string) *vaultv1.GetCredentialResponse {
			return &vaultv1.GetCredentialResponse{
				AuthScheme: vaultv1.AuthScheme_AUTH_SCHEME_API_KEY_HEADER, Value: []byte("k"),
				HeaderName: "X-Api-Key", TargetUrl: target,
			}
		}},
		{"http digest", func(target string) *vaultv1.GetCredentialResponse {
			return &vaultv1.GetCredentialResponse{
				AuthScheme: vaultv1.AuthScheme(credential.AuthSchemeHTTPDigest),
				Value:      []byte(`{"public_key":"pk-test","private_key":"sk-test"}`), TargetUrl: target,
			}
		}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			upstream, hits := startRecordingUpstream(t)
			useProductionUpstreamGuard(t, nil, nil)
			h, token := handlerWithVault(t, tc.resp(upstream.URL))
			audit := &mockAuditQueue{}
			h.audit = audit

			req := httptest.NewRequest(http.MethodGet, "/v1/call/"+testSvcUUIDA+"/v1/messages", nil)
			req.Header.Set("Authorization", "Bearer "+token)
			rw := httptest.NewRecorder()
			h.ServeHTTP(rw, req)

			if rw.Code != http.StatusBadGateway {
				t.Fatalf("status = %d, want 502 (body %q)", rw.Code, rw.Body.String())
			}
			if n := hits.Load(); n != 0 {
				t.Fatalf("upstream received %d requests, want 0", n)
			}
			u, _ := url.Parse(upstream.URL)
			if body := rw.Body.String(); strings.Contains(body, u.Hostname()) || strings.Contains(body, u.Port()) {
				t.Fatalf("response body %q names the refused address", body)
			}
			events := audit.captured()
			if len(events) != 1 || events[0].EventType != "proxy.error" || events[0].Payload["upstream_status"] != http.StatusBadGateway {
				t.Fatalf("audit events = %+v, want one proxy.error with upstream_status 502", events)
			}
		})
	}
}

// The OAuth2 client-credentials forward is refused the same way. The token
// endpoint stays on the exchanger's own client; only the upstream is guarded.
func TestOAuth2ClientCredentialsUpstreamAtLoopbackIsRefused(t *testing.T) {
	tokenSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"access_token":"tok","expires_in":3600}`))
	}))
	defer tokenSrv.Close()
	upstream, hits := startRecordingUpstream(t)
	useProductionUpstreamGuard(t, nil, nil)

	h := testHandler()
	h.tokenExchanger = credential.NewTokenExchangerAllowPrivate()
	h.tokenCache = cache.NewTokenCache()
	payload := []byte(`{"token_url":"` + tokenSrv.URL + `/t","client_id":"c","client_secret":"s"}`)
	credResp := &vault.GetCredentialResponse{
		AuthScheme: int32(credential.AuthSchemeOAuth2ClientCredentials),
		Plaintext:  payload,
		TargetURL:  upstream.URL,
	}
	rw := httptest.NewRecorder()
	h.handleOAuth2ClientCredentials(rw, httptest.NewRequest(http.MethodGet, "/", nil), credResp, "tenant-test-uuid-0001", testSvcUUIDA, "agent_cc_test", time.Now())

	if rw.Code != http.StatusBadGateway {
		t.Fatalf("status = %d, want 502", rw.Code)
	}
	if n := hits.Load(); n != 0 {
		t.Fatalf("upstream received %d requests, want 0", n)
	}
}

// With the production check active, an upstream at an allowed (private) address
// is still forwarded through ServeHTTP, and the connection goes to the vetted IP.
func TestUpstreamAtPrivateAddressStillForwards(t *testing.T) {
	upstream, hits := startRecordingUpstream(t)
	u, _ := url.Parse(upstream.URL)
	var dialed string
	useProductionUpstreamGuard(t,
		func(_ context.Context, host string) ([]netip.Addr, error) {
			if host != "backend.internal" {
				return nil, fmt.Errorf("stub resolver: unknown host %q", host)
			}
			return []netip.Addr{netip.MustParseAddr("10.213.1.5")}, nil
		},
		func(ctx context.Context, network, addr string) (net.Conn, error) {
			dialed = addr
			// Map the fake private address to the loopback listener.
			return (&net.Dialer{}).DialContext(ctx, network, u.Host)
		})
	h, token := handlerWithVault(t, &vaultv1.GetCredentialResponse{
		AuthScheme: vaultv1.AuthScheme_AUTH_SCHEME_API_KEY_HEADER, Value: []byte("k"),
		HeaderName: "X-Api-Key", TargetUrl: "http://backend.internal:" + u.Port(),
	})

	req := httptest.NewRequest(http.MethodGet, "/v1/call/"+testSvcUUIDA+"/v1/messages", nil)
	req.Header.Set("Authorization", "Bearer "+token)
	rw := httptest.NewRecorder()
	h.ServeHTTP(rw, req)

	if rw.Code != http.StatusOK {
		body, _ := io.ReadAll(rw.Body)
		t.Fatalf("status = %d, want 200 (body %s)", rw.Code, body)
	}
	if n := hits.Load(); n != 1 {
		t.Fatalf("upstream received %d requests, want 1", n)
	}
	if want := "10.213.1.5:" + u.Port(); dialed != want {
		t.Fatalf("dialed %q, want the vetted ip %q", dialed, want)
	}
}

// Every forward to a registered upstream must be built by the handler's
// newUpstreamProxy (upstream.go); a bare httputil.NewSingleHostReverseProxy
// anywhere else would use the default transport and skip the dial-time check.
func TestNoUnguardedReverseProxyConstruction(t *testing.T) {
	files, err := filepath.Glob("*.go")
	if err != nil {
		t.Fatal(err)
	}
	for _, f := range files {
		if strings.HasSuffix(f, "_test.go") || f == "upstream.go" {
			continue
		}
		src, err := os.ReadFile(f)
		if err != nil {
			t.Fatal(err)
		}
		if strings.Contains(string(src), "NewSingleHostReverseProxy(") {
			t.Errorf("%s builds a reverse proxy without newUpstreamProxy", f)
		}
	}
}

// A proxy built with no base transport, and the any/empty scopes of egressBase
// with no flow transport, carry the request through dialGuardTransport; only a
// public scope gets the public transport. This is what makes the dial-time
// check apply to every service.
func TestEveryUpstreamBaseEndsInADialCheck(t *testing.T) {
	h := testHandler()
	for _, scope := range []string{"", "any"} {
		if got := h.egressBase(scope, nil); got != dialGuardTransport {
			t.Errorf("egressBase(%q, nil) = %T, want dialGuardTransport", scope, got)
		}
	}
	for _, scope := range []string{"public", "bogus"} {
		if got := h.egressBase(scope, nil); got != h.publicTransport {
			t.Errorf("egressBase(%q, nil) = %T, want the public transport", scope, got)
		}
	}

	// With a nil base the upstreamTransport falls back to dialGuardTransport.
	upstream, hits := startRecordingUpstream(t)
	useProductionUpstreamGuard(t, nil, nil)
	target, _ := url.Parse(upstream.URL)
	proxy := h.newUpstreamProxy(target, nil)
	rw := httptest.NewRecorder()
	proxy.ServeHTTP(rw, httptest.NewRequest(http.MethodGet, "/", nil))
	if rw.Code != http.StatusBadGateway || hits.Load() != 0 {
		t.Fatalf("nil-base proxy to loopback: status %d, upstream hits %d, want 502 and 0", rw.Code, hits.Load())
	}
}

// Every address range the dial-time check refuses is also refused by the
// public-scope guard of internal/egress, so a public-scope service gets the
// union of both checks (the public guard is the stricter one). The ranges are
// sampled at their first, second, last and a middle address.
func TestPublicRangesCoverDialGuardRanges(t *testing.T) {
	for _, p := range upstreamBlockedPrefixes {
		first := p.Masked().Addr()
		samples := []netip.Addr{first, first.Next(), lastAddrOf(p), midAddrOf(p)}
		for _, a := range samples {
			if !p.Contains(a) {
				continue
			}
			if !isBlockedUpstreamAddr(a) {
				t.Fatalf("%s in %s is not refused by the dial check itself", a, p)
			}
			if egress.IsPublicIP(net.IP(a.AsSlice())) {
				t.Errorf("%s (in %s, refused by the dial check) counts as public for the public-scope guard", a, p)
			}
		}
	}
}

func lastAddrOf(p netip.Prefix) netip.Addr {
	b := p.Masked().Addr().AsSlice()
	for i := range b {
		bitsBefore := i * 8
		switch {
		case bitsBefore >= p.Bits():
			b[i] = 0xff
		case bitsBefore+8 > p.Bits():
			b[i] |= 0xff >> uint(p.Bits()-bitsBefore)
		}
	}
	a, _ := netip.AddrFromSlice(b)
	return a
}

func midAddrOf(p netip.Prefix) netip.Addr {
	b := p.Masked().Addr().AsSlice()
	if p.Bits() < len(b)*8 {
		b[len(b)-1] ^= 0x01
		b[len(b)-2] |= 0x01
	}
	a, _ := netip.AddrFromSlice(b)
	return a
}
