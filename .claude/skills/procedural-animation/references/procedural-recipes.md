# Procedural animation recipes

Contents: second-order dynamics, frame-rate independent smoothing, spring chains, leg stepper,
engine spring bones.

## Second-order dynamics

```text
init(f, z, r, x0):
  k1 = z / (pi f); k2 = 1 / (2 pi f)^2; k3 = r z / (2 pi f)
  xp = x0; y = x0; yd = 0

update(dt, x):
  xd = (x - xp) / dt; xp = x                       # or pass a known velocity
  k2_stable = max(k2, dt*dt/2 + dt*k1/2, dt*k1)    # clamps to stay stable at large dt
  y = y + dt * yd
  yd = yd + dt * (x + k3*xd - y - k1*yd) / k2_stable
  return y
```

- f: speed of response (Hz). z: 0 wobbles forever, 0.5 to 0.7 snappy with overshoot, 1 no
  overshoot. r: 0 eases in, 1 responds at once, above 1 overshoots, below 0 anticipates.
- Works for floats, vectors and (with care) angles; for rotations, run it on an angle around
  one axis or on a direction vector and renormalise.
- The clamp line is t3ssel8r's; with it the spring stays stable even past the stable step, but
  the motion changes at low frame rates, so the check still flags those springs.

## Frame-rate independent smoothing

`value = lerp(value, target, 1 - exp(-speed * dt))` replaces `lerp(value, target, 0.1)` per
frame. Half-life form: `speed = ln(2) / half_life`.

## Spring chains (tails, ears, antennas)

1. Per bone: rest direction from the animated pose; a tip point simulated with a spring toward
   the rest tip; gravity and an inertia term from the parent's motion.
2. Keep bone length: after the spring step, re-project the tip to the bone length.
3. Collide tips with body spheres; push out along the normal.
4. Rotate each bone from rest direction to the simulated direction; process root to tip.

## Leg stepper (spiders, mechs, creatures)

```text
for each leg in group order:
  rest = body.transform * leg.rest_offset, projected to ground by a ray cast
  predicted = rest + body.velocity * step_time * 0.5
  if not leg.stepping and |leg.foot - rest| > threshold and other_group_planted:
     leg.start = leg.foot; leg.goal = predicted; leg.t = 0; leg.stepping = true
  if leg.stepping:
     leg.t += dt / step_time
     leg.foot = lerp(leg.start, leg.goal, ease(leg.t)) + up * arc_height * sin(pi * leg.t)
     if leg.t >= 1: leg.stepping = false
  solve IK from hip to leg.foot
body height = average planted foot height + ride height; body tilt from front-back and
left-right foot height differences, smoothed by a spring
```

## Engine spring bones

| Engine | Built-in |
|---|---|
| Godot | `SpringBoneSimulator3D` (4.4 and later) with `SpringBoneCollision3D` shapes, as a `Skeleton3D` modifier |
| Unity | Animation Rigging `Damped Transform` constraint; spring bone packages exist for VRM models |
| Unreal | AnimDynamics node (springs and limits on chains), Spring Controller node, Rigid Body node, Control Rig |
| three.js | None; implement the chain on bones after the mixer update |
