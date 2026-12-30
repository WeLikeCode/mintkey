package main

import (
	"context"
	"errors"
	"net"
	"net/http"
	"net/netip"
	"time"
)

// errUpstreamAddrRefused is the fixed error returned when an upstream address is
// refused at dial time. It deliberately carries no host or IP so nothing about
// the refused address can reach a response body or a log line.
var errUpstreamAddrRefused = errors.New("upstream address not permitted")

// upstreamBlockedPrefixes are the address ranges upstream forwards never dial:
// loopback, link-local, unspecified, multicast and reserved.
//
// RFC 1918 (10/8, 172.16/12, 192.168/16) and ULA (fc00::/7) are intentionally
// NOT listed: self-hosted backends legitimately live on private networks, and
// refusing them would be a breaking change outside the scope of this guard.
var upstreamBlockedPrefixes = []netip.Prefix{
	netip.MustParsePrefix("127.0.0.0/8"),    // loopback
	netip.MustParsePrefix("169.254.0.0/16"), // link-local
	netip.MustParsePrefix("0.0.0.0/32"),     // unspecified (not 0/8: OrbStack's host gateway is 0.250.250.254)
	netip.MustParsePrefix("224.0.0.0/4"),    // multicast
	netip.MustParsePrefix("240.0.0.0/4"),    // reserved
	netip.MustParsePrefix("::1/128"),        // loopback
	netip.MustParsePrefix("fe80::/10"),      // link-local
	netip.MustParsePrefix("::/128"),         // unspecified
	netip.MustParsePrefix("ff00::/8"),       // multicast
}

// isBlockedUpstreamAddr reports whether an upstream forward must not dial ip.
// IPv4-mapped IPv6 addresses (::ffff:a.b.c.d) are checked as their IPv4 form.
func isBlockedUpstreamAddr(ip netip.Addr) bool {
	ip = ip.Unmap().WithZone("")
	for _, p := range upstreamBlockedPrefixes {
		if p.Contains(ip) {
			return true
		}
	}
	return false
}

// Package-level seams. Production code never reassigns them; test code swaps
// them (and restores them with t.Cleanup) so tests that use httptest servers on
// loopback keep working while dedicated tests exercise the production check.
// They are unexported variables, not environment variables or config, so the
// guard cannot be turned off in a running deployment.
var (
	// upstreamAddrBlocked decides whether a resolved address is refused.
	upstreamAddrBlocked = isBlockedUpstreamAddr
	// upstreamLookup resolves a hostname to its addresses.
	upstreamLookup = func(ctx context.Context, host string) ([]netip.Addr, error) {
		return net.DefaultResolver.LookupNetIP(ctx, "ip", host)
	}
	// upstreamDial opens the connection to an already-vetted IP:port.
	upstreamDial = (&net.Dialer{Timeout: 30 * time.Second, KeepAlive: 30 * time.Second}).DialContext
)

// guardedUpstreamDial resolves the host of addr, refuses the dial if ANY
// resolved address is blocked, and then dials the vetted IP itself (never the
// hostname again, so a second DNS answer cannot change the destination).
// Literal-IP hosts go through the same check. It reads the seams at call time.
func guardedUpstreamDial(ctx context.Context, network, addr string) (net.Conn, error) {
	host, port, err := net.SplitHostPort(addr)
	if err != nil {
		return nil, errUpstreamAddrRefused
	}
	var ips []netip.Addr
	if ip, perr := netip.ParseAddr(host); perr == nil {
		ips = []netip.Addr{ip}
	} else if ips, err = upstreamLookup(ctx, host); err != nil {
		return nil, err
	}
	if len(ips) == 0 {
		return nil, errUpstreamAddrRefused
	}
	for _, ip := range ips {
		if upstreamAddrBlocked(ip) {
			return nil, errUpstreamAddrRefused
		}
	}
	var lastErr error
	for _, ip := range ips {
		conn, derr := upstreamDial(ctx, network, net.JoinHostPort(ip.Unmap().WithZone("").String(), port))
		if derr == nil {
			return conn, nil
		}
		lastErr = derr
	}
	return nil, lastErr
}

// dialGuardTransport is the transport every forward to a registered upstream
// uses unless a flow supplies a stricter or flow-specific one (the public
// transport of internal/egress, the digest transport that wraps this one). It
// starts from http.DefaultTransport's settings; only the dialer is replaced.
// Proxy is cleared because a proxy hop would make the dial-time check apply to
// the proxy instead of the upstream.
//
// It is named dialGuardTransport, not upstreamTransport, because
// upstreamTransport is the type of upstream.go that strips Accept-Encoding and
// wraps one of these as its base.
//
// It is declared as an http.RoundTripper so a test can stand in for it (the way
// the other seams above are swapped) to serve an https target without a network;
// production code never reassigns it.
var dialGuardTransport http.RoundTripper = func() *http.Transport {
	t := http.DefaultTransport.(*http.Transport).Clone()
	t.Proxy = nil
	t.DialContext = guardedUpstreamDial
	return t
}()
