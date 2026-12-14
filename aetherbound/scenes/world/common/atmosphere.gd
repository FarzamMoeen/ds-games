## Day / night and weather for an outdoor floor. FloorBase adds one when FloorData.outdoors is
## set. It takes the scene's authored WorldEnvironment and "Sun" light as the midday look and
## blends them toward dawn, dusk and night palettes as GameState.time_of_day advances. At night
## the light becomes a cool moon instead of going dark.
##
## Weather ("clear", "cloudy", "rain", "mist", "snow") changes every few minutes, picked by
## FloorData.weather_weights. It dims the light, thickens the fog and, when it rains, drops rain
## around the camera and plays the rain loop; snow drifts down in soft flakes, without the loop. Changes blend over several seconds. Time and
## weather live in GameState, so they are saved.
class_name Atmosphere
extends Node

## Real seconds for one in-game hour (60 = a 24-minute day).
@export var seconds_per_hour := 60.0
## Seconds a weather change takes to blend in.
@export var weather_blend_time := 8.0

const NIGHT_SKY_TOP := Color(0.03, 0.05, 0.14)
const NIGHT_HORIZON := Color(0.1, 0.13, 0.27)
const NIGHT_LIGHT := Color(0.55, 0.66, 1.0)
const NIGHT_FOG := Color(0.12, 0.15, 0.28)
const GOLD_HORIZON := Color(1.0, 0.62, 0.4)
const GOLD_LIGHT := Color(1.0, 0.72, 0.48)
const GOLD_SKY_TOP := Color(0.32, 0.33, 0.62)
const GREY := Color(0.55, 0.58, 0.63)

## name -> [light multiplier, fog multiplier, desaturation 0..1]
const WEATHER := {
	"clear": [1.0, 1.0, 0.0],
	"cloudy": [0.72, 1.6, 0.45],
	"rain": [0.5, 3.2, 0.7],
	"mist": [0.75, 6.0, 0.35],
	"snow": [0.8, 3.0, 0.5],
}

var floor_node: FloorBase
var env: Environment
var sun: DirectionalLight3D
var sky_mat: ProceduralSkyMaterial
var rain: CPUParticles3D
var snow: CPUParticles3D
## 0 = full night, 1 = full day (read by tests and the HUD).
var daylight := 1.0

var _day := {}                      # authored midday values
var _from := "clear"                # weather blending from ...
var _blend := 1.0                   # ... toward GameState.weather (0 → 1)
var _next_change := 0.0             # seconds until the weather is re-rolled
var _rng := RandomNumberGenerator.new()


func bind(f: FloorBase) -> void:
	floor_node = f
	_rng.randomize()
	var we := f.find_child("WorldEnvironment", false, false) as WorldEnvironment
	sun = f.find_child("Sun", false, false) as DirectionalLight3D
	if we and we.environment:
		# Our own copy: the scene's Environment is cached and shared, and must stay the midday look.
		we.environment = we.environment.duplicate(true)
		env = we.environment
	if env and env.sky:
		sky_mat = env.sky.sky_material as ProceduralSkyMaterial
	_capture_day()
	_build_rain()
	_from = GameState.weather
	_blend = 1.0
	_next_change = _rng.randf_range(180.0, 360.0)
	apply()


func _capture_day() -> void:
	_day = {
		"sun_rot": sun.rotation_degrees if sun else Vector3(-38, 35, 0),
		"sun_col": sun.light_color if sun else Color.WHITE,
		"sun_energy": sun.light_energy if sun else 1.0,
		"ambient": env.ambient_light_energy if env else 1.0,
		"fog_col": env.fog_light_color if env else Color.WHITE,
		"fog_density": env.fog_density if env else 0.0,
		"vfog_density": env.volumetric_fog_density if env else 0.0,
		"sky_top": sky_mat.sky_top_color if sky_mat else Color.SKY_BLUE,
		"horizon": sky_mat.sky_horizon_color if sky_mat else Color.WHITE,
		"ground_h": sky_mat.ground_horizon_color if sky_mat else Color.WHITE,
		"ground_b": sky_mat.ground_bottom_color if sky_mat else Color.WHITE,
	}


func _build_rain() -> void:
	rain = CPUParticles3D.new()
	rain.name = "Rain"
	rain.amount = 1400
	rain.lifetime = 1.1
	rain.local_coords = false
	rain.emitting = false
	rain.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	rain.emission_box_extents = Vector3(18, 0.5, 18)
	rain.direction = Vector3(0.08, -1, 0.04)
	rain.spread = 2.0
	rain.gravity = Vector3(0, -9.8, 0)
	rain.initial_velocity_min = 18.0
	rain.initial_velocity_max = 22.0
	var q := QuadMesh.new()
	q.size = Vector2(0.04, 0.8)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	m.albedo_color = Color(0.8, 0.86, 0.97, 0.6)
	q.material = m
	rain.mesh = q
	add_child(rain)
	snow = CPUParticles3D.new()
	snow.name = "Snow"
	snow.amount = 900
	snow.lifetime = 5.0
	snow.local_coords = false
	snow.emitting = false
	snow.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	snow.emission_box_extents = Vector3(20, 0.5, 20)
	snow.direction = Vector3(0.2, -1, 0.1)
	snow.spread = 25.0
	snow.gravity = Vector3(0.3, -1.2, 0.1)
	snow.initial_velocity_min = 1.2
	snow.initial_velocity_max = 2.2
	snow.scale_amount_min = 0.6
	snow.scale_amount_max = 1.4
	var flake := QuadMesh.new()
	flake.size = Vector2(0.09, 0.09)
	var fm := StandardMaterial3D.new()
	fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	fm.albedo_texture = Effects.soft_dot()
	fm.albedo_color = Color(1, 1, 1, 0.9)
	flake.material = fm
	snow.mesh = flake
	add_child(snow)


func _process(delta: float) -> void:
	if floor_node == null:
		return
	if not get_tree().paused:
		GameState.time_of_day = fposmod(GameState.time_of_day + delta / seconds_per_hour, 24.0)
		_next_change -= delta
		if _next_change <= 0.0:
			_next_change = _rng.randf_range(180.0, 360.0)
			set_weather(_roll_weather())
	if _blend < 1.0:
		_blend = minf(1.0, _blend + delta / maxf(weather_blend_time, 0.01))
	var cam := get_viewport().get_camera_3d()
	if cam:
		rain.global_position = cam.global_position + Vector3.UP * 12.0
		snow.global_position = cam.global_position + Vector3.UP * 8.0
	apply()


## Jump to an hour (0-24).
func set_time(hour: float) -> void:
	GameState.time_of_day = fposmod(hour, 24.0)
	apply()


## Change the weather; `instant` skips the blend.
func set_weather(w: String, instant := false) -> void:
	if not WEATHER.has(w):
		return
	_from = GameState.weather if not instant else w
	GameState.weather = w
	_blend = 1.0 if instant else 0.0
	AudioManager.set_weather_sound("rain" if w == "rain" else "")
	if w != _from and w != "clear":
		EventBus.notice.emit(_weather_notice(w), "info")
	apply()


func _weather_notice(w: String) -> String:
	match w:
		"rain":
			return "Rain sweeps in across the floor."
		"mist":
			return "A mist rolls up from the cloud sea."
		"cloudy":
			return "Clouds gather overhead."
		"snow":
			return "Snow begins to fall."
	return ""


func _roll_weather() -> String:
	var weights: Dictionary = floor_node.floor_data.weather_weights if floor_node.floor_data else {}
	if weights.is_empty():
		return "clear"
	var total := 0.0
	for k in weights:
		total += float(weights[k])
	var r := _rng.randf() * total
	for k in weights:
		r -= float(weights[k])
		if r <= 0.0:
			return str(k)
	return "clear"


## Weather factors blended between the previous and current weather.
func _weather_factors() -> Array:
	var a: Array = WEATHER.get(_from, WEATHER["clear"])
	var b: Array = WEATHER.get(GameState.weather, WEATHER["clear"])
	var k := smoothstep(0.0, 1.0, _blend)
	return [lerpf(a[0], b[0], k), lerpf(a[1], b[1], k), lerpf(a[2], b[2], k)]


## Recompute light, sky and fog for the current time and weather.
func apply() -> void:
	var h := GameState.time_of_day
	# Daylight: 0 at night, 1 from mid-morning to mid-afternoon, smooth through dawn and dusk.
	var s := sin((h - 6.0) / 12.0 * PI)
	daylight = clampf(smoothstep(-0.2, 0.35, s), 0.0, 1.0)
	# Golden hours: just after sunrise and just before sunset.
	var gold := clampf(exp(-pow(h - 6.6, 2.0) / 0.9) + exp(-pow(h - 17.5, 2.0) / 0.9), 0.0, 1.0)
	var wf := _weather_factors()
	var light_k: float = wf[0]
	var fog_k: float = wf[1]
	var grey_k: float = wf[2]
	if sun:
		var day_rot: Vector3 = _day["sun_rot"]
		if daylight > 0.02:
			# The sun arcs from east (6:00) to west (18:00); highest at noon.
			var arc := clampf((h - 6.0) / 12.0, 0.0, 1.0)
			sun.rotation_degrees = Vector3(-lerpf(8.0, absf(day_rot.x) + 22.0, maxf(s, 0.0)), day_rot.y + lerpf(80.0, -80.0, arc), 0.0)
		else:
			sun.rotation_degrees = Vector3(-42.0, day_rot.y + 150.0, 0.0)      # the moon
		var col := NIGHT_LIGHT.lerp(_day["sun_col"], daylight).lerp(GOLD_LIGHT, gold * 0.7)
		sun.light_color = col.lerp(GREY, grey_k * 0.5)
		sun.light_energy = lerpf(0.32, _day["sun_energy"], daylight) * light_k
		sun.shadow_enabled = true
	if env:
		env.ambient_light_energy = lerpf(0.32, _day["ambient"], daylight) * lerpf(1.0, light_k, 0.6)
		var fog_col := NIGHT_FOG.lerp(_day["fog_col"], daylight).lerp(GOLD_HORIZON, gold * 0.35)
		env.fog_light_color = fog_col.lerp(GREY * lerpf(0.3, 1.0, daylight), grey_k * 0.6)
		env.fog_density = _day["fog_density"] * fog_k
		env.volumetric_fog_density = _day["vfog_density"] * lerpf(1.0, fog_k, 0.6)
	if sky_mat:
		var top := NIGHT_SKY_TOP.lerp(_day["sky_top"], daylight).lerp(GOLD_SKY_TOP, gold * 0.5)
		var hor := NIGHT_HORIZON.lerp(_day["horizon"], daylight).lerp(GOLD_HORIZON, gold * 0.75)
		var dim := lerpf(0.25, 1.0, daylight)
		sky_mat.sky_top_color = top.lerp(GREY * dim, grey_k)
		sky_mat.sky_horizon_color = hor.lerp(GREY * dim * 1.1, grey_k)
		sky_mat.ground_horizon_color = sky_mat.sky_horizon_color
		sky_mat.ground_bottom_color = NIGHT_HORIZON.lerp(_day["ground_b"], daylight).lerp(GREY * dim, grey_k)
	rain.emitting = GameState.weather == "rain" and _blend > 0.3
	snow.emitting = GameState.weather == "snow" and _blend > 0.3


## "06:30" for the HUD.
static func clock_text(hour: float) -> String:
	var minutes := int(fposmod(hour, 24.0) * 60.0)
	return "%02d:%02d" % [minutes / 60, minutes % 60]
