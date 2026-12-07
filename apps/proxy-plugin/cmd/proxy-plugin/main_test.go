package main

import (
	"net/netip"
	"os"
	"testing"
)

// TestMain lets the existing tests, which use httptest servers on loopback as
// upstreams, keep reaching them: it replaces only the address check. Tests that
// assert the production behaviour restore it with useProductionUpstreamGuard.
func TestMain(m *testing.M) {
	upstreamAddrBlocked = func(netip.Addr) bool { return false }
	os.Exit(m.Run())
}
