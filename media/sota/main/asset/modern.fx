// The modern look over the whole picture. values[0]: how far zoomed in, where the camera has drifted to (y, z) and how
// white the flash between parts is. values[1].x: whether to smooth stair-stepped edges (FXAA), which lettering is
// better without.
float level(float3 c)
{
    return dot(c, float3(0.299, 0.587, 0.114));
}

float4 effect(float2 uv, float4 color)
{
    float2 p = (uv - 0.5) / values[0].x + 0.5 + values[0].yz;
    float3 here = picture(p).rgb;
    if (values[1].x > 0.5)
    {
        // Along any hard step in brightness, takes in what lies either side of it.
        float2 e = 1.0 / size;
        float nw = level(picture(p + float2(-e.x, -e.y)).rgb), ne = level(picture(p + float2(e.x, -e.y)).rgb);
        float sw = level(picture(p + float2(-e.x, e.y)).rgb), se = level(picture(p + float2(e.x, e.y)).rgb);
        float mid = level(here);
        float least = min(mid, min(min(nw, ne), min(sw, se))), most = max(mid, max(max(nw, ne), max(sw, se)));
        // The way the edge runs, and how far to look along it.
        float2 along = float2((sw + se) - (nw + ne), (nw + sw) - (ne + se));
        float scale = 1.0 / (min(abs(along.x), abs(along.y)) + max((nw + ne + sw + se) * 0.03125, 0.0078125));
        along = clamp(along * scale, float2(-8.0, -8.0), float2(8.0, 8.0)) * e;
        float3 near = 0.5 * (picture(p - along / 6.0).rgb + picture(p + along / 6.0).rgb);
        float3 far = near * 0.5 + 0.25 * (picture(p - along * 0.5).rgb + picture(p + along * 0.5).rgb);
        float seen = level(far);
        here = seen < least || seen > most ? near : far;
    }
    return float4(lerp(here, float3(1.0, 1.0, 1.0), values[0].w), 1.0);
}
