package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"

	vaultv1 "github.com/mintkey/mintkey/packages/go/vault/v1"
	"github.com/mintkey/mintkey/services/proxy-plugin/internal/cache"
	"github.com/mintkey/mintkey/services/proxy-plugin/internal/credential"
)

// targetRecorder is an httptest server that counts requests and remembers the
// X-Mintkey-Target header of the last one.
type targetRecorder struct {
	srv  *httptest.Server
	hits atomic.Int32
	hdr  atomic.Value // string
}

func newTargetRecorder(t *testing.T) *targetRecorder {
	t.Helper()
	r := &targetRecorder{}
	r.hdr.Store("")
	r.srv = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		r.hits.Add(1)
		r.hdr.Store(req.Header.Get("X-Mintkey-Target"))
		w.WriteHeader(http.StatusOK)
	}))
	t.Cleanup(r.srv.Close)
	return r
}

// The upstream target comes from the vault only. Neither the caller-supplied
// X-Mintkey-Target header nor the operator's DefaultTarget is used, on every
// auth path that used to fall back to them. The fake vault returns an EMPTY
// target URL. (Main's version of this test let DefaultTarget win; the merge
// keeps staging's stricter rule of the stored-target-only spec, so a DefaultTarget
// does not rescue a credential with no stored target either.)
func TestUpstreamTargetIgnoresCallerTargetHeader(t *testing.T) {
	tokenSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"access_token":"tok","token":"tok","expires_in":3600}`))
	}))
	defer tokenSrv.Close()

	mustJSON := func(v any) []byte {
		b, err := json.Marshal(v)
		if err != nil {
			t.Fatal(err)
		}
		return b
	}
	cases := []struct {
		name string
		resp *vaultv1.GetCredentialResponse
	}{
		{"generic header credential", &vaultv1.GetCredentialResponse{
			AuthScheme: vaultv1.AuthScheme_AUTH_SCHEME_API_KEY_HEADER, Value: []byte("k"), HeaderName: "X-Api-Key",
		}},
		{"oauth2 client credentials", &vaultv1.GetCredentialResponse{
			AuthScheme: vaultv1.AuthScheme(credential.AuthSchemeOAuth2ClientCredentials),
			Value: mustJSON(credential.OAuth2ClientCredentialsCredential{
				TokenURL: tokenSrv.URL + "/t", ClientID: "c", ClientSecret: "s",
			}),
		}},
		{"oauth2 password grant", &vaultv1.GetCredentialResponse{
			AuthScheme: vaultv1.AuthScheme(credential.AuthSchemeOAuth2PasswordGrant),
			Value: mustJSON(credential.OAuth2PasswordGrantCredential{
				TokenURL:          tokenSrv.URL + "/t",
				CredentialFields:  map[string]string{"username": "u", "password": "p"},
				TokenResponsePath: "$.token",
			}),
		}},
		{"http digest", &vaultv1.GetCredentialResponse{
			AuthScheme: vaultv1.AuthScheme(credential.AuthSchemeHTTPDigest),
			Value:      []byte(`{"public_key":"pk-test","private_key":"sk-test"}`),
		}},
	}

	serve := func(t *testing.T, resp *vaultv1.GetCredentialResponse, defaultTarget, headerTarget string) *httptest.ResponseRecorder {
		h, token := handlerWithVault(t, resp)
		h.cfg.DefaultTarget = defaultTarget
		h.tokenExchanger = credential.NewTokenExchangerAllowPrivate()
		h.tokenCache = cache.NewTokenCache()
		req := httptest.NewRequest(http.MethodGet, "/v1/call/"+testSvcUUIDA+"/v1/messages", nil)
		req.Header.Set("Authorization", "Bearer "+token)
		req.Header.Set("X-Mintkey-Target", headerTarget)
		rw := httptest.NewRecorder()
		h.ServeHTTP(rw, req)
		return rw
	}

	for _, tc := range cases {
		t.Run(tc.name+"/no default target", func(t *testing.T) {
			hdrServer := newTargetRecorder(t)
			rw := serve(t, tc.resp, "", hdrServer.srv.URL)
			if rw.Code != http.StatusBadGateway {
				t.Fatalf("status = %d, want 502 (no target)", rw.Code)
			}
			if n := hdrServer.hits.Load(); n != 0 {
				t.Fatalf("header-named server received %d requests, want 0", n)
			}
		})
		t.Run(tc.name+"/default target and header are both ignored", func(t *testing.T) {
			a, b := newTargetRecorder(t), newTargetRecorder(t)
			rw := serve(t, tc.resp, a.srv.URL, b.srv.URL)
			if rw.Code != http.StatusBadGateway {
				t.Fatalf("status = %d, want 502 (no stored target)", rw.Code)
			}
			if n := a.hits.Load(); n != 0 {
				t.Fatalf("default target received %d requests, want 0", n)
			}
			if n := b.hits.Load(); n != 0 {
				t.Fatalf("header-named server received %d requests, want 0", n)
			}
		})
	}
}
