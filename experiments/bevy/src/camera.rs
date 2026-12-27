use bevy::prelude::*;
use std::cell::{Cell, RefCell};
use wasm_bindgen::prelude::*;

pub const FOV: f32 = 44_f32.to_radians();

#[derive(Clone, Copy)]
struct Orbit {
    target: Vec3,
    yaw: f32,
    pitch: f32,
    distance: f32,
}

impl Orbit {
    fn new(from: Vec3, target: Vec3) -> Self {
        let offset = from - target;
        Self {
            target,
            yaw: offset.x.atan2(offset.z),
            pitch: offset.y.atan2(offset.xz().length()),
            distance: offset.length().clamp(22., 2300.),
        }
    }

    fn transform(self) -> Transform {
        let rotation = Quat::from_rotation_y(self.yaw) * Quat::from_rotation_x(-self.pitch);
        Transform::from_translation(self.target + rotation * Vec3::Z * self.distance)
            .with_rotation(rotation)
    }
}

thread_local! {
    static VIEW: Cell<Orbit> = Cell::new(Orbit::new(Vec3::new(-620.,510.,660.),Vec3::new(-10.,80.,-110.)));
    static BUILDINGS: RefCell<Vec<Vec<[f32;3]>>> = const { RefCell::new(Vec::new()) };
}

pub fn transform() -> Transform {
    VIEW.get().transform()
}

#[wasm_bindgen]
pub fn current_view() -> Vec<f32> {
    let orbit = VIEW.get();
    let mut pose = orbit.transform().translation.to_array().to_vec();
    pose.extend(orbit.target.to_array());
    pose
}

#[wasm_bindgen]
pub fn look_at(x: f32, y: f32, z: f32, tx: f32, ty: f32, tz: f32) {
    VIEW.set(Orbit::new(Vec3::new(x, y, z), Vec3::new(tx, ty, tz)));
}

// Drag and pan deltas are fractions of viewport height, independent of pixel density.
#[wasm_bindgen]
pub fn navigate(dx: f32, dy: f32, pan_x: f32, pan_y: f32, scale: f32) {
    let mut view = VIEW.get();
    view.yaw -= dx * std::f32::consts::TAU;
    view.pitch = (view.pitch + dy * std::f32::consts::TAU).clamp(
        0.014 * std::f32::consts::PI,
        std::f32::consts::FRAC_PI_2 - 1e-6,
    );
    let span = 2. * view.distance * (FOV / 2.).tan();
    view.target += Quat::from_rotation_y(view.yaw) * Vec3::new(-pan_x, 0., -pan_y) * span;
    view.distance = (view.distance * scale).clamp(22., 2300.);
    VIEW.set(view);
}

#[wasm_bindgen]
pub fn walk(right: f32, forward: f32) {
    let mut view = VIEW.get();
    view.target += Quat::from_rotation_y(view.yaw) * Vec3::new(right, 0., -forward);
    VIEW.set(view);
}

pub fn remember(vertices: &[[f32; 3]]) {
    BUILDINGS.with_borrow_mut(|rows| rows.push(vertices.to_vec()));
}

// Two-sided Möller–Trumbore test on the exact roof and wall triangles.
#[wasm_bindgen]
pub fn pick(x: f32, y: f32) -> i32 {
    let view = transform();
    let half = (FOV / 2.).tan();
    let ray = view.rotation * Vec3::new(x * half, y * half, -1.);
    let mut closest = 6000.;
    let mut hit = -1;
    BUILDINGS.with_borrow(|rows| {
        for (index, row) in rows.iter().enumerate() {
            for tri in row.chunks_exact(3) {
                let a = Vec3::from(tri[0]);
                let b = Vec3::from(tri[1]) - a;
                let c = Vec3::from(tri[2]) - a;
                let p = ray.cross(c);
                let det = b.dot(p);
                if det.abs() < 1e-7 {
                    continue;
                }
                let t = view.translation - a;
                let u = t.dot(p) / det;
                if !(0.0..=1.0).contains(&u) {
                    continue;
                }
                let q = t.cross(b);
                let v = ray.dot(q) / det;
                let depth = c.dot(q) / det;
                if v >= 0. && u + v <= 1. && depth >= 1. && depth < closest {
                    closest = depth;
                    hit = index as i32;
                }
            }
        }
    });
    hit
}
