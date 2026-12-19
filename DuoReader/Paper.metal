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
    float lift;
};

vertex PaperVaryings paperVertex(uint index [[vertex_id]],
                                const device PaperVertex *vertices [[buffer(0)]]) {
    PaperVertex v = vertices[index];
    // The raised side is nearer. The depth attachment resolves the fold.
    float4 clip = float4(2 * v.position.x - 1, 1 - 2 * v.position.y,
                         0.95 - 0.9 * v.position.z, 1);
    return {clip, v.uv, v.position.w, v.position.z};
}

// The archive's two light banks reflect only on the bend. Derivative-based
// filtering softens a compressed glint instead of aliasing over the type.
float glint(float facing, float center, float spread) {
    float width = max(spread, fwidth(facing) * 1.35);
    float offset = (facing - center) / width;
    return exp2(-offset * offset) * (spread / width);
}

fragment half4 paperFragment(PaperVaryings in [[stage_in]],
                             texture2d<half> front [[texture(0)]],
                             texture2d<half> back [[texture(1)]]) {
    constexpr sampler page(coord::normalized, address::clamp_to_edge,
                           filter::linear, mip_filter::linear);
    half3 recto = front.sample(page, in.uv.xy).rgb;
    half3 verso = back.sample(page, in.uv.zw).rgb;
    float grazing = saturate(1 - in.facing * in.facing);
    float3 ink = float3(in.facing >= 0 ? recto : verso);
    // Diffuse light falls off around the roll. Preserve the printed ink
    // while giving the paper a broad half-tone before the narrow glint.
    float turn = smoothstep(0.0, 0.12, in.lift);
    float3 sheet = ink * (1 - 0.19 * grazing - 0.22 * grazing * grazing);
    sheet *= 1.0 - 0.052 * turn * saturate(-in.facing);
    float3 warm = float3(1.0, 0.67, 0.29) * glint(in.facing, -0.52, 0.13);
    float3 cold = float3(0.26, 0.74, 1.0) * glint(in.facing, 0.31, 0.12);
    float lift = smoothstep(0.0, 0.055, in.lift);
    float stock = smoothstep(0.18, 0.84, dot(ink, float3(0.21, 0.72, 0.07)));
    sheet += (warm * 0.105 + cold * 0.125) * lift * stock * grazing;
    return half4(half3(saturate(sheet)), 1.0h);
}
