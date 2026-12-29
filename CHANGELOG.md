# Changelog

## 1.14.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## [Unreleased]

### Fixed
- `POST /api/v1/auth/login` now returns `503` instead of an unhandled `500` when
  `keycloak_client_id` is unset; the guard checks all three required OIDC settings
  before building the Keycloak authorization URL.

### Added
- Targeted tests for the login redirect: state, nonce, and S256 PKCE challenge in
  the Keycloak authorization URL, plus the missing-client_id 503 path.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Added
- OIDC authentication service with Keycloak JWT validation (RS256)
- Role-based access control: viewer, analyst, admin (hierarchy: admin > analyst > viewer)
- FastAPI dependencies for role enforcement on API endpoints
- Demo mode bypass for local development (no auth required)
- TokenClaims dataclass with user info and extracted roles
- JWKS caching with 1-hour TTL for Keycloak public keys
- Authentication tests: 9 new tests covering service and dependencies

### Testing
- Backend: 9 new auth tests (service validation, role hierarchy, dependencies)
- Total backend tests: 86 (was 77)
- Frontend tests unchanged: 19

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Fixed
- Search mime_type filter: treat empty string as no filter (previously returned zero results)

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to Signal Pilot are documented here.

## [1.0.0] — 2026-10-16

### Added
- FastAPI backend with SQLite persistent storage
- BM25 search engine with inverted index and deterministic ranking
- Document ingestion API with tokenization (lowercase, alphanumeric)
- Snippet generation with query term context highlighting
- Search API with pagination and relevance-based result ordering
- React + TypeScript frontend with Vite dev server
- Typed API client derived from actual backend routes
- Upload, search, and document detail workflows
- Loading, error, and empty states in UI
- Docker backend/frontend Dockerfiles with nonroot users
- docker-compose.yaml with persistent volumes and Keycloak (auth pending)
- GitHub Actions CI workflow (backend pytest, frontend build/test)
- Portfolio JSON, README, and this changelog

## [1.0.1] — 2026-10-23

### Added
- MIME type filter for search API (`mime_type` query parameter)
- BM25 search engine filters results by mime_type
- Frontend SearchBar with MIME type dropdown filter (Text, Markdown, JSON, All)
- Filter integrates with pagination (limit/offset)
- Applied filters returned in search response metadata

### Testing
- Backend: 2 new search engine tests, 2 new API tests for mime_type filter
- Frontend: 6 new SearchBar component tests with filter interaction
