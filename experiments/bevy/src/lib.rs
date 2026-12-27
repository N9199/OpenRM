//! Minimal browser renderer for the existing Relieve cache. Units are metres.
use bevy::{asset::RenderAssetUsages, prelude::*, render::render_resource::PrimitiveTopology};
mod camera;
use wasm_bindgen::prelude::*;

#[derive(Resource, Default)]
struct Batch {
    positions: Vec<[f32; 3]>,
    colors: Vec<[f32; 4]>,
}

impl Batch {
    fn triangle(&mut self, points: [Vec3; 3], color: [f32; 3]) {
        self.positions.extend(points.map(|p| p.to_array()));
        self.colors.extend([[color[0], color[1], color[2], 1.]; 3]);
    }

    fn polygon(&mut self, p: &[Vec3], color: [f32; 3], bottom: Option<f32>) {
        let xy: Vec<f64> = p.iter().flat_map(|v| [v.x as f64, v.z as f64]).collect();
        for t in earcutr::earcut(&xy, &[], 2)
            .expect("valid scene ring")
            .chunks_exact(3)
        {
            self.triangle([p[t[0]], p[t[1]], p[t[2]]], color);
        }
        let Some(bottom) = bottom else {
            return;
        };
        for (a, b) in p.iter().copied().zip(p.iter().copied().cycle().skip(1)) {
            let c = a.with_y(bottom);
            let d = b.with_y(bottom);
            let light = 0.48 + 0.32 * (b - a).normalize_or_zero().x.abs();
            let shade = color.map(|v| v * light);
            self.triangle([a, b, c], shade);
            self.triangle([c, b, d], shade);
        }
    }
}

fn points(row: &serde_json::Value, h: f32) -> Vec<Vec3> {
    row.as_array()
        .unwrap()
        .iter()
        .map(|p| {
            Vec3::new(
                p[0].as_f64().unwrap() as f32 * 0.1,
                h,
                p[1].as_f64().unwrap() as f32 * 0.1,
            )
        })
        .collect()
}

#[wasm_bindgen]
pub fn start(json: &str, surface: Option<Vec<f32>>) {
    let data: serde_json::Value = serde_json::from_str(json).expect("Relieve scene adapter");
    let mut batch = Batch::default();
    if let Some(surface) = surface {
        // Same unindexed triangle stream as the Three.js terrain experiment.
        // Each record has nine position floats followed by linear RGB.
        assert_eq!(surface.len() % 12, 0);
        for t in surface.chunks_exact(12) {
            batch.triangle(
                [0, 3, 6].map(|i| Vec3::from_slice(&t[i..])),
                [t[9], t[10], t[11]],
            );
        }
    } else {
        batch.polygon(
            &[[-750., -750.], [750., -750.], [750., 750.], [-750., 750.]]
                .map(|[x, z]| Vec3::new(x, -0.5, z)),
            [0.76, 0.72, 0.61],
            None,
        );
        for line in data["ground"].as_array().unwrap() {
            let (width, h, color) = match line[0].as_str().unwrap() {
                "park" => {
                    batch.polygon(&points(&line[1], -0.3), [0.24, 0.51, 0.25], None);
                    continue;
                }
                "river" => (34., 0.5, [0.025, 0.37, 0.5]),
                "canal" => (7., 0.42, [0.04, 0.44, 0.53]),
                "walk" => (2.3, 0.35, [1., 0.91, 0.75]),
                "bridge" => (11., 0.7, [0.31, 0.34, 0.39]),
                "major" => (12., 0.2, [0.23, 0.29, 0.33]),
                _ => (7., 0.1, [0.36, 0.41, 0.45]),
            };
            for segment in points(&line[1], h).windows(2) {
                let (a, b) = (segment[0], segment[1]);
                let r = (b - a).cross(Vec3::Y).normalize_or_zero() * width * 0.5;
                batch.triangle([a - r, b - r, a + r], color);
                batch.triangle([a + r, b - r, b + r], color);
            }
        }
    }
    for row in data["blocks"].as_array().unwrap() {
        let h = row[1].as_f64().unwrap() as f32;
        let color = match row[2].as_u64().unwrap() {
            0 => [0.025, 0.42, 0.40],
            1 => [0.31, 0.25, 0.72],
            _ => [0.93, 0.56, 0.17],
        };
        let first = batch.positions.len();
        let base = row[3].as_f64().unwrap_or(0.) as f32;
        let bottom = row[4].as_f64().unwrap_or(0.) as f32;
        batch.polygon(&points(&row[0], h + base), color, Some(bottom));
        camera::remember(&batch.positions[first..]);
    }
    App::new()
        .insert_resource(batch)
        .insert_resource(ClearColor(Color::srgb(0.81, 0.9, 0.94)))
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                canvas: Some("#view".into()),
                fit_canvas_to_parent: true,
                ..default()
            }),
            ..default()
        }))
        .add_systems(Startup, setup)
        .add_systems(Update, sync_camera)
        .run();
}

fn sync_camera(mut view: Single<&mut Transform, With<Camera3d>>) {
    view.set_if_neq(camera::transform());
}

fn setup(
    mut commands: Commands,
    mut batch: ResMut<Batch>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
) {
    let mesh = Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::RENDER_WORLD,
    )
    .with_inserted_attribute(
        Mesh::ATTRIBUTE_POSITION,
        std::mem::take(&mut batch.positions),
    )
    .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, std::mem::take(&mut batch.colors));
    commands.spawn((
        Mesh3d(meshes.add(mesh)),
        MeshMaterial3d(materials.add(StandardMaterial {
            unlit: true,
            cull_mode: None,
            ..default()
        })),
    ));
    commands.spawn((
        Camera3d::default(),
        bevy::core_pipeline::tonemapping::Tonemapping::None,
        Projection::Perspective(PerspectiveProjection {
            far: 6000.,
            fov: camera::FOV,
            near: 1.,
            ..default()
        }),
        camera::transform(),
    ));
}
