// Shaped effects for three.js: solid puffs, shards, rings and leaves that swell and shrink.
// One draw call per shape, no textures, no transparency, no GLSL: any renderer and any material.
import * as THREE from 'three';

const flat = (points) => {
    // a thin plate seen from both sides
    const shape = new THREE.Shape(points.map((p) => new THREE.Vector2(...p)));
    return new THREE.ExtrudeGeometry(shape, { depth: 0.06, bevelEnabled: false });
};
const SHAPES = {
    puff: (facets) => new THREE.IcosahedronGeometry(1, facets ? 1 : 2),
    shard: () => new THREE.OctahedronGeometry(1).scale(0.35, 1, 0.35),
    ring: () => new THREE.TorusGeometry(1, 0.09, 6, 28).rotateX(Math.PI / 2),
    leaf: () =>
        flat([
            [0, -1],
            [0.5, 0],
            [0, 1],
            [-0.5, 0],
        ]),
    streak: () => new THREE.BoxGeometry(0.06, 0.06, 2),
};

// Shape and timing only: the game gives the colours, from its art direction.
// size: radius at birth, at its peak and at death; peak: when, as a share of the life.
export const RECIPES = {
    dust: { shape: 'puff', count: 5, life: [0.35, 0.6], size: [0.06, 0.24, 0], peak: 0.35, speed: [0.5, 1.4], lift: 0.7, drag: 3, spread: 0.2 },
    smoke: { shape: 'puff', count: 1, life: [1.6, 2.6], size: [0.12, 0.42, 0], peak: 0.55, speed: [0.05, 0.25], lift: 1, drag: 0.4, spread: 0.08 },
    sparks: { shape: 'shard', count: 9, life: [0.25, 0.5], size: [0.2, 0.14, 0], peak: 0.2, speed: [3, 6], lift: 2, gravity: 12, drag: 1, aim: true },
    collect: { shape: 'shard', count: 12, life: [0.4, 0.75], size: [0.1, 0.26, 0], peak: 0.25, speed: [2, 3.6], lift: 2.4, gravity: 5, drag: 2, spin: 6 },
    ring: { shape: 'ring', count: 1, life: [0.45, 0.45], size: [0.2, 1.7, 1.9], peak: 0.8, speed: [0, 0], thin: true },
    confetti: { shape: 'leaf', count: 70, life: [2, 3.4], size: [0.13, 0.15, 0], peak: 0.7, speed: [2, 6], lift: 7, gravity: 6, drag: 1.6, spin: 9, spread: 1.5 },
    leaves: { shape: 'leaf', count: 1, life: [5, 8], size: [0, 0.15, 0], peak: 0.15, speed: [0.4, 1.1], lift: -0.5, spin: 2, sway: 0.9, spread: 9 },
    streaks: { shape: 'streak', count: 1, life: [0.22, 0.4], size: [0.4, 1, 0], peak: 0.4, speed: [0, 0], aim: true },
};

const range = ([a, b], t) => a + (b - a) * t;

export class Effects {
    // material(shape): the game's own material for a shape, such as () => air(toonMaterial())
    // onPlay(name): called at every play; log it for the bot as {event: 'vfx', id: name}
    // facets: coarse puffs, for a flat-shaded low-poly game
    constructor(scene, { material, facets = false, recipes = RECIPES, max = 220, onPlay = () => {}, random = Math.random }) {
        Object.assign(this, { scene, material, facets, recipes, max, onPlay, random, pools: {}, owed: {}, seen: new Set() });
        this.dummy = new THREE.Object3D();
        this.colour = new THREE.Color();
    }
    pool(shape) {
        if (this.pools[shape]) return this.pools[shape];
        const geometry = SHAPES[shape](this.facets),
            white = new Float32Array(geometry.attributes.position.count * 3).fill(1);
        geometry.setAttribute('color', new THREE.BufferAttribute(white, 3)); // for vertexColors
        const mesh = new THREE.InstancedMesh(geometry, this.material(shape), this.max);
        mesh.setColorAt(0, this.colour.set('#fff')); // makes the colour buffer before the first draw
        mesh.count = 0;
        mesh.frustumCulled = false;
        mesh.name = `fx-${shape}`;
        if (shape === 'streak') mesh.userData.ink = false;
        this.scene.add(mesh);
        return (this.pools[shape] = { mesh, live: [] });
    }
    // at: Vector3; colours: hex list; along: Vector3 the effect is thrown or aimed; scale: of sizes
    play(name, at, { colours = ['#ffffff'], along, scale = 1, count, quiet = false } = {}) {
        const r = this.recipes[name],
            { live } = this.pool(r.shape);
        for (let i = 0; i < (count ?? r.count) && live.length < this.max; i++) {
            const a = this.random() * 6.283,
                out = range(r.speed, this.random()) * scale,
                far = (r.spread ?? 0) * this.random() * scale;
            const v = new THREE.Vector3(Math.cos(a) * out, (r.lift ?? 0) * (0.6 + this.random() * 0.6), Math.sin(a) * out);
            if (along) v.add(along);
            live.push({
                r, v, scale, age: 0, seed: a,
                p: new THREE.Vector3(Math.cos(a * 7) * far, 0, Math.sin(a * 7) * far).add(at),
                life: range(r.life, this.random()),
                turn: new THREE.Euler(r.thin ? 0 : a, r.thin ? 0 : a * 3, 0),
                colour: colours[Math.floor(this.random() * colours.length)],
            });
        }
        if (!quiet) this.onPlay(name);
    }
    // a steady stream: call every frame with how many plays a second it wants now
    stream(key, name, at, dt, perSecond, options) {
        let owed = (this.owed[key] ?? 0) + dt * perSecond;
        for (; owed >= 1; owed--) {
            this.play(name, at, { ...options, quiet: this.seen.has(key) });
            this.seen.add(key);
        }
        this.owed[key] = owed;
    }
    update(dt) {
        const { dummy, colour } = this;
        for (const pool of Object.values(this.pools)) {
            pool.live = pool.live.filter((one) => (one.age += dt) < one.life);
            pool.live.forEach((one, i) => {
                const { r, v, p } = one,
                    t = one.age / one.life,
                    [born, peak, dead] = r.size;
                v.y -= (r.gravity ?? 0) * dt;
                v.multiplyScalar(Math.exp(-(r.drag ?? 0) * dt));
                p.addScaledVector(v, dt);
                if (r.sway) p.x += Math.sin(one.age * 2 + one.seed) * r.sway * dt;
                const size = t < r.peak
                    ? born + (peak - born) * (1 - (1 - t / r.peak) ** 2)
                    : peak + (dead - peak) * ((t - r.peak) / (1 - r.peak)) ** 1.5;
                dummy.position.copy(p);
                if (r.aim) {
                    dummy.lookAt(p.x + v.x, p.y + v.y, p.z + v.z);
                    if (r.shape === 'shard') dummy.rotateX(Math.PI / 2);
                } else dummy.rotation.set(one.turn.x + (r.spin ?? 0) * one.age, one.turn.y + (r.spin ?? 0) * 0.6 * one.age, 0);
                dummy.scale.setScalar(Math.max(1e-4, size * one.scale));
                if (r.thin) dummy.scale.y *= 1 - t; // a ring closes by getting flat, not by fading
                dummy.updateMatrix();
                pool.mesh.setMatrixAt(i, dummy.matrix);
                pool.mesh.setColorAt(i, colour.set(one.colour));
            });
            pool.mesh.count = pool.live.length;
            pool.mesh.instanceMatrix.needsUpdate = pool.mesh.instanceColor.needsUpdate = true;
        }
    }
    get alive() {
        return Object.values(this.pools).reduce((n, pool) => n + pool.live.length, 0);
    }
    dispose() {
        for (const { mesh } of Object.values(this.pools)) {
            this.scene.remove(mesh);
            mesh.geometry.dispose();
            mesh.material.dispose();
            mesh.dispose();
        }
        this.pools = {};
    }
}
