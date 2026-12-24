// Premium Chrome Shader v5: TRUE BULLETPROOF (All tails are vec4<f32>)
struct ToolbarItemUniform {
    position: vec4<f32>,
    size: vec4<f32>,
    color: vec4<f32>,
    item_type_and_shape: vec4<f32>, // .x = item_type, .y = shape
}

struct ToolbarUniform {
    position: vec4<f32>,
    size: vec4<f32>,
    background_color: vec4<f32>,
    visible_and_pad: vec4<f32>, // .x = visible
}

struct ChromeUniforms {
    model_pos: vec4<f32>,
    model_scale: vec4<f32>,
    border_thickness: f32,
    corner_radius: f32,
    glow_radius: f32,
    aspect_ratio: f32,
    border_color: vec4<f32>,
    header_color: vec4<f32>,
    glow_color: vec4<f32>,
    view: mat4x4<f32>,
    projection: mat4x4<f32>,
    toolbar: ToolbarUniform,
    toolbar_items: array<ToolbarItemUniform, 16>,
    toolbar_items_count_and_pad: vec4<f32>, // .x = count
}

@group(0) @binding(0)
var<uniform> uniforms: ChromeUniforms;

struct VertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
}

@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
    var out_pos: vec2<f32>;
    switch (vertex_index) {
        case 0u: { out_pos = vec2<f32>(-1.0, -1.0); }
        case 1u: { out_pos = vec2<f32>( 1.0, -1.0); }
        case 2u: { out_pos = vec2<f32>( 1.0,  1.0); }
        case 3u: { out_pos = vec2<f32>(-1.0, -1.0); }
        case 4u: { out_pos = vec2<f32>( 1.0,  1.0); }
        case 5u: { out_pos = vec2<f32>(-1.0,  1.0); }
        default: { out_pos = vec2<f32>(0.0, 0.0); }
    }
    
    let border_scale = uniforms.model_scale.xy + vec2<f32>(uniforms.border_thickness * 3.0);
    let local_pos = vec4<f32>(out_pos.x * border_scale.x, out_pos.y * border_scale.y, 0.001, 1.0);
    let world_pos = local_pos + vec4<f32>(uniforms.model_pos.x, uniforms.model_pos.y, 0.0, 0.0);
    let clip_pos = uniforms.projection * uniforms.view * world_pos;

    var out: VertexOutput;
    out.position = clip_pos;
    out.uv = out_pos * 0.5 + 0.5;
    return out;
}

fn rounded_box_sdf(uv: vec2<f32>, size: vec2<f32>, radius: f32) -> f32 {
    let q = abs(uv) - size + radius;
    return min(max(q.x, q.y), 0.0) + length(max(q, vec2<f32>(0.0))) - radius;
}

fn circle_sdf(uv: vec2<f32>, center: vec2<f32>, radius: f32) -> f32 {
    return length(uv - center) - radius;
}

fn cross_sdf(uv: vec2<f32>, center: vec2<f32>, size: f32, thickness: f32) -> f32 {
    let local = uv - center;
    let rot_x = local.x * 0.7071 - local.y * 0.7071;
    let rot_y = local.x * 0.7071 + local.y * 0.7071;
    let cross_dist = min(abs(rot_x), abs(rot_y)) - thickness;
    return max(cross_dist, length(local) - size);
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
    let centered_uv = (in.uv - 0.5) * vec2<f32>(uniforms.aspect_ratio, 1.0);
    let half_size = vec2<f32>(uniforms.aspect_ratio, 1.0) * 0.5;
    let radius = uniforms.corner_radius;
    
    let dist = rounded_box_sdf(centered_uv, half_size, radius);
    
    var color = vec4<f32>(0.0);
    var alpha = 0.0;

    // 1. GLOW
    let glow_dist = dist - uniforms.border_thickness;
    if (glow_dist < uniforms.glow_radius && glow_dist > -uniforms.border_thickness) {
        let glow_factor = 1.0 - smoothstep(0.0, uniforms.glow_radius, glow_dist);
        color += uniforms.glow_color * glow_factor * 0.5;
        alpha = max(alpha, glow_factor * 0.5);
    }

    // 2. РАМКА
    if (dist < uniforms.border_thickness && dist > -0.01) {
        let edge_smooth = smoothstep(uniforms.border_thickness, uniforms.border_thickness - 0.003, dist);
        color += uniforms.border_color * edge_smooth;
        alpha = max(alpha, edge_smooth);
    }

    // 3. TOOLBAR ФОН
    if (uniforms.toolbar.visible_and_pad.x > 0.5) {
        let toolbar_pos = uniforms.toolbar.position.xy;
        let toolbar_size = uniforms.toolbar.size.xy;
        let toolbar_uv = (in.uv - toolbar_pos) / toolbar_size;
        
        if (toolbar_uv.x >= 0.0 && toolbar_uv.x <= 1.0 && toolbar_uv.y >= 0.0 && toolbar_uv.y <= 1.0) {
            color += uniforms.toolbar.background_color;
            alpha = max(alpha, uniforms.toolbar.background_color.a);
        }
    }

    // 4. TOOLBAR ITEMS
    if (uniforms.toolbar.visible_and_pad.x > 0.5) {
        let items_count = i32(uniforms.toolbar_items_count_and_pad.x);
        let toolbar_pos = uniforms.toolbar.position.xy;
        let toolbar_size = uniforms.toolbar.size.xy;
        
        for (var i = 0; i < 16; i = i + 1) {
            if (i >= items_count) { break; }
            
            let item = uniforms.toolbar_items[i];
            let item_pos = toolbar_pos + item.position.xy * toolbar_size;
            let item_size = item.size.xy;
            let item_uv = (in.uv - item_pos) / item_size;
            
            if (item_uv.x >= 0.0 && item_uv.x <= 1.0 && item_uv.y >= 0.0 && item_uv.y <= 1.0) {
                let item_type = i32(item.item_type_and_shape.x);
                let shape = i32(item.item_type_and_shape.y);
                let center = vec2<f32>(0.5, 0.5);
                
                if (item_type == 0) { // SDF_BUTTON
                    if (shape == 0) { // cross_only (без круга)
                        // Рисуем только крестик, оптимизированный под размер toolbar
                        if (cross_sdf(item_uv, center, 0.35, 0.04) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                        }
                    } else if (shape == 1) { // circle
                        if (circle_sdf(item_uv, center, 0.4) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                        }
                    } else if (shape == 2) { // square
                        if (rounded_box_sdf(item_uv - center, vec2<f32>(0.8, 0.8), 0.0) < 0.0) {
                            color = item.color;
                            alpha = 1.0;
                        }
                    }
                } else if (item_type == 3) { // SEPARATOR
                    if (abs(item_uv.x - 0.5) < 0.02) {
                        color = item.color;
                        alpha = 1.0;
                    }
                }
            }
        }
    }

    if (dist > 0.003) {
        discard;
    }

    return vec4<f32>(color.rgb, alpha);
}
