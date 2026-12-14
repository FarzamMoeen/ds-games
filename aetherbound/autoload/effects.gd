## One-shot visual effects, built from CPUParticles3D (they work on every renderer and need no
## textures): hit sparks, block sparks, dust puffs, bursts, the level-up column, the Waystone rest
## swirl and bone dust when an enemy falls. Each effect frees itself once its particles are done.
## Gameplay events arrive through EventBus; the player and the AoE circles also call dust() /
## burst() directly.
extends Node

## How many effects are alive right now (tests and the FPS overlay read it).
var live := 0


func _ready() -> void:
	EventBus.damage_dealt.connect(_on_damage_dealt)
	EventBus.enemy_killed.connect(func(e: Node3D) -> void:
		if is_instance_valid(e):
			bone_dust(e.get_parent(), e.global_position))
	EventBus.player_leveled_up.connect(func(_l: int) -> void:
		var p := _player()
		if p:
			level_up(p))
	EventBus.game_saved.connect(func(_s: int, reason: String) -> void:
		var p := _player()
		if p and reason == "waystone":
			rest_swirl(p))


func _player() -> Player:
	return get_tree().get_first_node_in_group("player") as Player


func _on_damage_dealt(target: Node3D, info: DamageInfo) -> void:
	if not is_instance_valid(target) or not target.is_inside_tree():
		return
	var at := info.position if info.position != Vector3.ZERO else target.global_position + Vector3.UP
	var parent := target.get_parent()
	match info.result:
		DamageInfo.Result.HIT:
			var colour := Color(1.0, 0.95, 0.75) if not info.critical else Color(1.0, 0.7, 0.3)
			if target is Player:
				colour = Color(1.0, 0.35, 0.3)
			sparks(parent, at, colour, 26 if info.critical else 14)
		DamageInfo.Result.BLOCKED:
			sparks(parent, at, Color(1.0, 0.8, 0.35), 18, 7.0)
		DamageInfo.Result.PARRIED, DamageInfo.Result.GUARD_BREAK:
			sparks(parent, at, Color(0.7, 0.9, 1.0), 36, 9.0)


# --- Effects -------------------------------------------------------------------------------

## Short bright streaks flying out from `at`.
func sparks(parent: Node, at: Vector3, colour: Color, amount := 16, speed := 6.0) -> CPUParticles3D:
	var p := _make(parent, at, amount, 0.35)
	p.mesh = _quad(0.06, colour, true)
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = speed * 0.5
	p.initial_velocity_max = speed
	p.gravity = Vector3(0, -12, 0)
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.4
	p.scale_amount_curve = _fade_curve()
	return p


## A low, slow puff of dust (dodges, landings, slams).
func dust(parent: Node, at: Vector3, size := 1.0) -> CPUParticles3D:
	var p := _make(parent, at + Vector3.UP * 0.1, int(10 * clampf(size, 0.5, 4.0)), 0.9)
	p.mesh = _quad(0.35 * size, Color(0.62, 0.55, 0.45, 0.55), false)
	p.direction = Vector3.UP
	p.spread = 80.0
	p.initial_velocity_min = 0.6 * size
	p.initial_velocity_max = 1.8 * size
	p.gravity = Vector3(0, -0.6, 0)
	p.damping_min = 1.5
	p.damping_max = 2.5
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_radius = 0.4 * size
	p.emission_ring_inner_radius = 0.1
	p.emission_ring_height = 0.05
	p.scale_amount_curve = _grow_fade_curve()
	return p


## A coloured burst of glowing motes (skills).
func burst(parent: Node, at: Vector3, colour: Color, amount := 24) -> CPUParticles3D:
	var p := _make(parent, at, amount, 0.7)
	p.mesh = _quad(0.12, colour, true)
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = 2.0
	p.initial_velocity_max = 4.5
	p.gravity = Vector3(0, 1.5, 0)
	p.damping_min = 3.0
	p.damping_max = 4.0
	p.scale_amount_curve = _fade_curve()
	return p


## Golden motes rising around the player.
func level_up(player: Node3D) -> CPUParticles3D:
	var p := _make(player, player.global_position, 60, 1.8)
	p.mesh = _quad(0.1, Color(1.0, 0.85, 0.4), true)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_radius = 1.0
	p.emission_ring_inner_radius = 0.7
	p.emission_ring_height = 0.1
	p.direction = Vector3.UP
	p.spread = 10.0
	p.initial_velocity_min = 2.0
	p.initial_velocity_max = 3.5
	p.gravity = Vector3.ZERO
	p.explosiveness = 0.3
	p.scale_amount_curve = _fade_curve()
	return p


## Blue motes spiralling up after a rest at a Waystone.
func rest_swirl(player: Node3D) -> CPUParticles3D:
	var p := _make(player, player.global_position, 50, 2.2)
	p.mesh = _quad(0.09, Color(0.5, 0.9, 1.0), true)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_radius = 1.2
	p.emission_ring_inner_radius = 0.9
	p.emission_ring_height = 0.2
	p.direction = Vector3.UP
	p.spread = 5.0
	p.initial_velocity_min = 1.2
	p.initial_velocity_max = 2.2
	p.orbit_velocity_min = 0.4
	p.orbit_velocity_max = 0.6
	p.gravity = Vector3.ZERO
	p.explosiveness = 0.1
	p.scale_amount_curve = _fade_curve()
	return p


## Pale bone dust where an enemy fell.
func bone_dust(parent: Node, at: Vector3) -> CPUParticles3D:
	var p := dust(parent, at, 1.4)
	p.mesh = _quad(0.4, Color(0.85, 0.82, 0.72, 0.5), false)
	return p


# --- Plumbing ------------------------------------------------------------------------------

func _make(parent: Node, at: Vector3, amount: int, life: float) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.emitting = false
	p.amount = maxi(1, amount)
	p.lifetime = life
	p.explosiveness = 0.95
	p.randomness = 0.4
	p.local_coords = false
	if parent == null or not parent.is_inside_tree():
		parent = get_tree().current_scene if get_tree().current_scene else get_tree().root
	parent.add_child(p)
	p.global_position = at
	p.emitting = true
	live += 1
	p.tree_exited.connect(func() -> void: live -= 1)
	p.finished.connect(p.queue_free)
	return p


var _dot: GradientTexture2D


## A soft round spot (white centre fading to clear), generated once and shared by every effect,
## so particles read as glowing motes rather than hard squares.
func soft_dot() -> GradientTexture2D:
	return _soft_dot()


func _soft_dot() -> GradientTexture2D:
	if _dot == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.45, Color(1, 1, 1, 0.75))
		_dot = GradientTexture2D.new()
		_dot.gradient = g
		_dot.fill = GradientTexture2D.FILL_RADIAL
		_dot.fill_from = Vector2(0.5, 0.5)
		_dot.fill_to = Vector2(1.0, 0.5)
		_dot.width = 64
		_dot.height = 64
	return _dot


func _quad(size: float, colour: Color, glow: bool) -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2(size, size) * 1.6
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_color = colour
	m.albedo_texture = _soft_dot()
	if glow:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	q.material = m
	return q


func _fade_curve() -> Curve:
	var c := Curve.new()
	c.add_point(Vector2(0.0, 1.0))
	c.add_point(Vector2(1.0, 0.0))
	return c


func _grow_fade_curve() -> Curve:
	var c := Curve.new()
	c.add_point(Vector2(0.0, 0.4))
	c.add_point(Vector2(0.4, 1.0))
	c.add_point(Vector2(1.0, 0.0))
	return c
