package main

// The dial-time upstream address check (#490) applies to every service, not
// only to public-scope ones. These tests drive all five flows (generic,
// classical key, digest, OAuth2 client credentials, OAuth2 password grant)
// through ServeHTTP with the production check active, for the scopes "" and
// "any" (which have no public-only restriction).

import (
	"context"
	"errors"
	"net"
	"net/http"
	"net/netip"
	"net/url"
	"sync"
	"testing"
)

// dialRecorder is an upstreamDial stub that records every address it is asked
// to dial. With forwardTo empty it always fails, so a dial that the check should
// have refused cannot reach anything; otherwise it connects to forwardTo (the
// address of a local listener standing in for the vetted IP).
type dialRecorder struct {
	mu        sync.Mutex
	dialed    []string
	forwardTo string
}

func (d *dialRecorder) dial(ctx context.Context, network, addr string) (net.Conn, error) {
	d.mu.Lock()
	d.dialed = append(d.dialed, addr)
	d.mu.Unlock()
	if d.forwardTo == "" {
		return nil, errors.New("test dial stub: no connection")
	}
	return (&net.Dialer{}).DialContext(ctx, network, d.forwardTo)
}

func (d *dialRecorder) addrs() []string {
	d.mu.Lock()
	defer d.mu.Unlock()
	return append([]string(nil), d.dialed...)
}

// (a) A service without a public-only scope whose stored target is, or
// resolves to, a loopback or link-local address is refused at dial time by every
// flow: no connection is attempted and the local server receives nothing.
func TestNonPublicScopeRefusesBlockedUpstreamAtDial(t *testing.T) {
	upstream, stats := countingUpstream(t)
	_, port, err := net.SplitHostPort(upstream.Listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	stubDNS := map[string][]netip.Addr{
		"rebinds.example":  {netip.MustParseAddr("169.254.169.254")},
		"loopback.example": {netip.MustParseAddr("127.0.0.1")},
	}
	targets := []string{
		upstream.URL,                        // 127.0.0.1:<port of a live local server>
		"http://127.0.0.1:" + port,          // same, spelled out
		"http://169.254.169.254",            // cloud metadata address
		"http://[::1]:" + port,              // v6 loopback
		"http://[::ffff:127.0.0.1]:" + port, // v4-mapped loopback
		"http://0.0.0.0:" + port,            // unspecified
		"http://rebinds.example:" + port,    // a name that resolves to link-local
		"http://loopback.example:" + port,   // a name that resolves to loopback
		"http://224.0.0.1:" + port,          // multicast
		"http://240.0.0.1:" + port,          // reserved
	}
	for _, scope := range []string{"", "any"} {
		for _, target := range targets {
			rec := &dialRecorder{}
			useProductionUpstreamGuard(t,
				func(_ context.Context, host string) ([]netip.Addr, error) {
					if ips, ok := stubDNS[host]; ok {
						return ips, nil
					}
					return nil, errors.New("stub resolver: unknown host " + host)
				}, rec.dial)

			recorders := scopedFlows(t, testHandler(), target, scope)
			for i, rw := range recorders {
				if rw.Code != http.StatusBadGateway {
					t.Fatalf("scope %q target %s %s flow: status = %d, want 502 (body %q)",
						scope, target, scopedFlowName(i), rw.Code, rw.Body.String())
				}
			}
			if got := rec.addrs(); len(got) != 0 {
				t.Fatalf("scope %q target %s: dialled %v, want no dial at all", scope, target, got)
			}
			if got, _, _ := stats(); got != 0 {
				t.Fatalf("scope %q target %s: the local server received %d requests, want 0", scope, target, got)
			}
		}
	}
}

// (b) A private (RFC 1918) target stays allowed for a service without a
// public-only scope, in every flow; the connection goes to the vetted address.
func TestNonPublicScopeStillReachesPrivateUpstream(t *testing.T) {
	upstream, stats := countingUpstream(t)
	u, _ := url.Parse(upstream.URL)
	for _, scope := range []string{"", "any"} {
		// The transport pools connections: drop them so this scope dials again.
		dialGuardTransport.(*http.Transport).CloseIdleConnections()
		rec := &dialRecorder{forwardTo: u.Host}
		useProductionUpstreamGuard(t,
			func(_ context.Context, host string) ([]netip.Addr, error) {
				if host == "backend.internal" {
					return []netip.Addr{netip.MustParseAddr("10.213.1.5")}, nil
				}
				return nil, errors.New("stub resolver: unknown host " + host)
			}, rec.dial)

		recorders := scopedFlows(t, testHandler(), "http://backend.internal:"+u.Port(), scope)
		assertAllFlowsReached(t, recorders)
		for _, addr := range rec.addrs() {
			if addr != "10.213.1.5:"+u.Port() {
				t.Fatalf("scope %q: dialled %q, want the vetted address 10.213.1.5:%s", scope, addr, u.Port())
			}
		}
		if len(rec.addrs()) == 0 {
			t.Fatalf("scope %q: no dial happened, the vetted address was not used", scope)
		}
	}
	if got, _, _ := stats(); got != 10 {
		t.Fatalf("the local server received %d requests, want 10 (5 flows x 2 scopes)", got)
	}
}

// (c) A public-scope service to a private address is refused with the
// public-scope text even while the dial-time check of #490 (which allows
// private addresses) is active: the stricter guard applies.
func TestPublicScopeRefusesPrivateAddressWithDialCheckActive(t *testing.T) {
	rec := &dialRecorder{}
	useProductionUpstreamGuard(t, nil, rec.dial)
	for _, target := range []string{"http://10.1.2.3", "http://192.168.1.5", "http://172.16.0.9", "http://[fd00::1]"} {
		assertAllFlowsNotAllowed(t, scopedFlows(t, testHandler(), target, "public"))
	}
	if got := rec.addrs(); len(got) != 0 {
		t.Fatalf("dialled %v, want none", got)
	}
}
