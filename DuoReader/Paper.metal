#include <metal_stdlib>
using namespace metal;

struct PaperVertex {
    float4 position;
    float4 uv;
};

struct PaperVaryings {
    float4 clip [[position]];
    float4 uv;
    float facing;
};

vertex PaperVaryings paperVertex(uint index [[vertex_id]],
                                const device PaperVertex *vertices [[buffer(0)]]) {
    PaperVertex v = vertices[index];
    // The raised side is nearer. The depth attachment resolves the fold.
    float4 clip = float4(2 * v.position.x - 1, 1 - 2 * v.position.y,
                         0.95 - 0.9 * v.position.z, 1);
    return {clip, v.uv, v.position.w};
}

fragment half4 paperFragment(PaperVaryings in [[stage_in]],
                             texture2d<half> front [[texture(0)]],
                             texture2d<half> back [[texture(1)]]) {
    constexpr sampler page(coord::normalized, address::clamp_to_edge,
                           filter::linear, mip_filter::linear);
    half3 recto = front.sample(page, in.uv.xy).rgb;
    half3 verso = back.sample(page, in.uv.zw).rgb;
    float grazing = saturate(1 - in.facing * in.facing);
    half light = half(1 - 0.28 * grazing * grazing);
    return half4((in.facing >= 0 ? recto : verso) * light, 1.0h);
}
