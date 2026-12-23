// Film camera for three.js r187: real lenses, focus pulls, eased moves and a gentle handheld,
// for play and for scenes. Works with WebGLRenderer too; the depth of field and motion blur in
// lensEffects() need WebGPURenderer (WebGPU, or its WebGL 2 fallback).
// Sample for the fictional game Lantern Keeper.
//
//   const cine = new CineCamera(camera, LOOKS, { reducedMotion });
//   scene.add(cine.body);              // the game moves cine.body, never the camera itself
//   cine.cut('explore');
//   cine.to('dialogue', 1.2);          // lens, aperture and handheld change together
//   cine.focusOn(keeper);              // an Object3D or metres
//   await cine.move({ to: [2, 1.6, 4], lookAt: [0, 1.4, 0], seconds: 5 });
//   // once per frame, after the game placed cine.body:
//   cine.update(seconds, renderer.domElement.height);
import * as THREE from 'three/webgpu';
import { Fn, Loop, convertToTexture, float, screenUV, uniform, vec2, vec3, vec4 } from 'three/tsl';
import { dof } from 'three/addons/tsl/display/DepthOfFieldNode.js';

// Full frame, the reference sensor of lens_calc.py, so its `vfov` is the angle seen here.
// PerspectiveCamera.setFocalLength() is not used: its film height changes with the aspect ratio.
const SENSOR_HEIGHT = 24; // mm

// Starting points (common practice). focal in mm; focus in metres; handheld in degrees.
// Copy the rows of docs/lens-plan.csv here. sharp: no depth of field, the rule while playing.
export const LOOKS = {
  title: { focal: 35, fstop: 2.8, focus: 4, handheld: 0.15 },
  explore: { focal: 24, fstop: 8, focus: 5, handheld: 0.1, sharp: true },
  action: { focal: 20, fstop: 11, focus: 5, handheld: 0, sharp: true },
  aim: { focal: 40, fstop: 8, focus: 12, handheld: 0, sharp: true },
  dialogue: { focal: 65, fstop: 2.8, focus: 2, handheld: 0.2 },
  reveal: { focal: 28, fstop: 5.6, focus: 20, handheld: 0 },
  ending: { focal: 50, fstop: 2, focus: 3, handheld: 0.15 },
};

export function verticalFov(focal, aspect) {
  // An upright phone turns the sensor: its short side covers the width of the screen.
  const height = aspect >= 1 ? SENSOR_HEIGHT : SENSOR_HEIGHT / aspect;
  return THREE.MathUtils.RAD2DEG * 2 * Math.atan(height / (2 * focal));
}

const ease = (t) => t * t * t * (t * (t * 6 - 15) + 10); // no jolt at either end

export class CineCamera {
  constructor(camera, looks = LOOKS, { reducedMotion = false } = {}) {
    this.camera = camera;
    this.looks = looks;
    this.reducedMotion = reducedMotion; // the player's option: no handheld, moves become cuts
    this.body = new THREE.Object3D();
    this.body.name = 'camera body';
    camera.position.set(0, 0, 0);
    camera.quaternion.identity();
    this.body.add(camera);
    this.uniforms = { focus: uniform(5), range: uniform(10), blur: uniform(0) };
    this.time = 0;
    this.target = null;
    this.travel = null;
    this.change = null;
    this.cut(Object.keys(looks)[0]);
  }

  #look(name) {
    const look = this.looks[name];
    if (!look) throw new Error(`Unknown camera look "${name}". Known: ${Object.keys(this.looks)}`);
    return { ...look, open: look.sharp ? 0 : 1 };
  }

  /** Changes the look at once, as an edit in a film. */
  cut(name) {
    this.now = this.#look(name);
    this.name = name;
    this.change = null;
    if (this.target === null) this.focus = this.now.focus;
  }

  /** Blends to another look. */
  to(name, seconds = 0.8) {
    if (name === this.name) return;
    this.change = { from: { ...this.now }, to: this.#look(name), seconds, passed: 0 };
    this.name = name;
  }

  /** Keeps an object, or a distance in metres, in focus. null returns to the look's own focus. */
  focusOn(target, { cut = false } = {}) {
    this.target = target;
    if (cut) this.focus = this.#wantedFocus();
  }

  /** Moves the body on an eased straight line. Resolves when it arrives or stop() is called. */
  move({ to, lookAt = null, seconds = 4 }) {
    this.stop();
    const end = new THREE.Object3D();
    end.position.set(...to);
    if (lookAt) aimAt(end, lookAt);
    else end.quaternion.copy(this.body.quaternion);
    return new Promise((done) => {
      this.travel = {
        from: this.body.position.clone(), turn: this.body.quaternion.clone(), end, done, passed: 0,
        seconds: this.reducedMotion ? 0 : seconds,
      };
    });
  }

  /** Ends a move where it is, so a skipped scene never leaves the camera travelling. */
  stop() {
    this.travel?.done();
    this.travel = null;
  }

  #wantedFocus() {
    if (this.target === null) return this.now.focus;
    if (typeof this.target === 'number') return this.target;
    // Distance along the view axis: that is what a focus plane is.
    this.body.updateWorldMatrix(true, true);
    const point = this.target.getWorldPosition(new THREE.Vector3());
    return Math.max(0.1, -this.camera.worldToLocal(point).z);
  }

  update(dt, heightPx) {
    this.time += dt;
    this.#blendLook(dt);
    this.#travelOn(dt);
    this.#breathe();
    const wanted = this.#wantedFocus();
    // About 0.3 s to reach a new subject, the same at any frame rate.
    this.focus = THREE.MathUtils.damp(this.focus, wanted, 10, dt);
    this.#applyLens(heightPx);
  }

  #blendLook(dt) {
    const c = this.change;
    if (!c) return;
    c.passed += dt;
    const t = ease(Math.min(1, c.passed / Math.max(c.seconds, 1e-6)));
    for (const key of ['focal', 'fstop', 'focus']) {
      this.now[key] = c.from[key] * (c.to[key] / c.from[key]) ** t; // even steps to the eye
    }
    for (const key of ['handheld', 'open']) {
      this.now[key] = THREE.MathUtils.lerp(c.from[key] ?? 0, c.to[key] ?? 0, t);
    }
    if (t >= 1) this.change = null;
  }

  #travelOn(dt) {
    const m = this.travel;
    if (!m) return;
    m.passed += dt;
    const t = m.seconds > 0 ? ease(Math.min(1, m.passed / m.seconds)) : 1;
    this.body.position.lerpVectors(m.from, m.end.position, t);
    this.body.quaternion.slerpQuaternions(m.turn, m.end.quaternion, t);
    if (t >= 1) this.stop();
  }

  #breathe() {
    const amount = this.reducedMotion ? 0 : THREE.MathUtils.degToRad(this.now.handheld ?? 0);
    const s = this.time;
    // Slow sines that do not line up read as a hand; fast noise reads as an earthquake.
    this.camera.rotation.set(
      amount * (Math.sin(s * 0.9) * 0.6 + Math.sin(s * 2.3 + 1) * 0.3),
      amount * (Math.sin(s * 0.7 + 2) * 0.7 + Math.sin(s * 1.9) * 0.3),
      amount * 0.4 * Math.sin(s * 0.5 + 4),
    );
  }

  #applyLens(heightPx) {
    const { focal, fstop, open } = this.now;
    const fov = verticalFov(focal, this.camera.aspect);
    if (Math.abs(fov - this.camera.fov) > 1e-4) {
      this.camera.fov = fov;
      this.camera.updateProjectionMatrix();
    }
    // Thin lens: the blur disc of a point at infinity, on the sensor, then in pixels. It reaches
    // half of that at twice the focus distance, which the ramp of the dof node copies.
    const distance = Math.max(this.focus * 1000, focal * 1.1);
    const disc = (focal * focal) / (fstop * (distance - focal));
    this.uniforms.focus.value = this.focus;
    this.uniforms.range.value = this.focus * 2;
    this.uniforms.blur.value = open * Math.min((disc / SENSOR_HEIGHT) * heightPx * 0.5, 40);
  }
}

/** Points an Object3D as a camera looks (down its -Z), which Object3D.lookAt does not do. */
export function aimAt(object, point) {
  const matrix = new THREE.Matrix4().lookAt(object.position, new THREE.Vector3(...point), object.up);
  object.quaternion.setFromRotationMatrix(matrix);
}

const BLUR_SAMPLES = 12;

/** Averages the image along each pixel's own motion while the shutter is open. */
function shutterBlur(image, velocity, shutter) {
  const source = convertToTexture(image);
  // The velocity is in clip space: twice as wide as UV space, with Y the other way up.
  const streak = velocity.xy.mul(vec2(0.5, -0.5)).mul(shutter);
  return Fn(() => {
    const sum = vec3(0).toVar();
    Loop(BLUR_SAMPLES, ({ i }) => {
      const along = float(i).add(0.5).div(BLUR_SAMPLES).sub(0.5);
      sum.addAssign(source.sample(screenUV.add(streak.mul(along))).rgb);
    });
    return vec4(sum.div(BLUR_SAMPLES), 1);
  })();
}

/**
 * Depth of field, then motion blur. Put it after temporal anti-aliasing and before bloom, so
 * blurred lamps still glow. `shutter` is the open share of a frame: 0.5 is the 180-degree film
 * shutter, 0 leaves motion blur out (the player's option).
 */
export function lensEffects(color, cine, { viewZ, velocity }, { depthOfField = true, shutter = 0 } = {}) {
  const { focus, range, blur } = cine.uniforms;
  let image = color;
  if (depthOfField) image = dof(image, viewZ, focus, range, blur);
  if (shutter > 0) image = shutterBlur(image, velocity, shutter);
  return image;
}
