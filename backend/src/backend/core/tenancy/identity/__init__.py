"""Who is acting: principals and roles, users, API tokens and invites, the auth middleware, and single sign-on.

    store   Principal, Role, the ORM tables, IdentityStore, token hashing
    auth    request authentication (bearer tokens, OIDC), role checks, the middleware, the WebSocket guard
    oidc    OIDC discovery and access-token verification

Dependency direction inside the package: auth and oidc use store; store imports neither.
"""
