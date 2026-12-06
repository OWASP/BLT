"""Main entry point for BLT-Dash Cybersecurity Dashboard - Cloudflare Worker"""

from js import Headers, Request, Response, URL

FRONTEND_SECURITY_HEADERS = {
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'SAMEORIGIN',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Content-Security-Policy': (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://owaspblt.org https://git.owaspblt.org; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "font-src 'self'; "
        "connect-src 'self' https://git.owaspblt.org; "
        "frame-ancestors 'self';"
    ),
}

async def on_fetch(request, env):
    """Main request handler"""
    url = URL.new(request.url)
    path = url.pathname

    # Redirect /dash and /dash/ to root (navigation-only redirect; browser addresses follow 302)
    if path == '/dash' or path == '/dash/':
        return Response.redirect(str(URL.new('/', request.url)), 302)

    # CORS headers
    cors_headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type',
    }

    # Handle CORS preflight
    if request.method == 'OPTIONS':
        return Response.new('', {'headers': cors_headers})

    # Sub-path rewrite: strip /dash prefix (e.g. /dash/logo.svg -> /logo.svg)
    if path.startswith('/dash/'):
        new_url = URL.new(request.url)
        new_url.pathname = path[5:]
        request = Request.new(str(new_url), request)

    # Serve static assets
    if hasattr(env, 'ASSETS'):
        asset_response = await env.ASSETS.fetch(request)
        js_headers = Headers.new(asset_response.headers)
        for key, value in FRONTEND_SECURITY_HEADERS.items():
            js_headers.set(key, value)
        for key, value in cors_headers.items():
            js_headers.set(key, value)
        return Response.new(
            asset_response.body,
            status=asset_response.status,
            headers=js_headers,
        )

    return Response.new(
        'Server misconfiguration: ASSETS binding is missing in wrangler.toml',
        {'status': 500, 'headers': cors_headers},
    )
