[package]
name = "mintkey"
edition = "v0.13.3"
version = "0.1.0"

[dependencies]
ael = { path = ".gen/ael" }
packs = { path = ".gen/packs" }

[ael]
# Repository-relative globs excluded from source indexing.
ignore = ["apps/admin-ui/e2e/fixtures/**", "apps/admin-ui/vitest.config.ts"]
