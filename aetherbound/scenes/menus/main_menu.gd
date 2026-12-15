## Title screen: 3D vignette of the knight on a floating island, main buttons (Continue and
## Load Game appear when there are saves), character creation (name, appearance previewed
## live, hardcore mode, save slot), the Load Game panel (three slots: load or delete), settings
## and credits. The Continue / Load / slot controls are built in code (Milestone 7).
extends Node3D

const SHIELD_KEYS := ["round", "badge", "rectangle", "spike", "none"]
const SHIELD_NAMES := ["Round shield", "Crested shield", "Tower shield", "Spiked shield", "No shield"]
const WEAPON_KEYS := ["1h_sword", "2h_sword"]
const WEAPON_NAMES := ["Arming sword", "Greatsword"]

@onready var knight: KnightModel = $KnightModel
@onready var pivot: Node3D = $CameraPivot
@onready var main_buttons: Control = %MainButtons
@onready var begin_button: Button = %BeginButton
@onready var settings_button: Button = %SettingsButton
@onready var credits_button: Button = %CreditsButton
@onready var quit_button: Button = %QuitButton
@onready var create_panel: Control = %CreatePanel
@onready var name_edit: LineEdit = %NameEdit
@onready var helmet_check: CheckBox = %HelmetCheck
@onready var cape_check: CheckBox = %CapeCheck
@onready var shield_option: OptionButton = %ShieldOption
@onready var weapon_option: OptionButton = %WeaponOption
@onready var enter_button: Button = %EnterButton
@onready var create_back: Button = %CreateBackButton
@onready var credits_panel: Control = %CreditsPanel
@onready var credits_back: Button = %CreditsBackButton
@onready var settings_panel: SettingsPanel = %SettingsPanel

var continue_button: Button
var load_button: Button
## The Memorial: hardcore climbers who fell (shown when there is at least one).
var memorial_button: Button
var memorial_panel: PanelContainer
var memorial_list: VBoxContainer
var _memorial_back: Button
var load_panel: PanelContainer
var hardcore_check: CheckBox
var slot_option: OptionButton
var slot_warning: Label
var _slot_rows: VBoxContainer
var _load_back: Button
## Slot waiting for a second Delete press, or -1.
var _confirm_delete := -1

var _t := 0.0


func _ready() -> void:
	GameState.in_game = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	for n in SHIELD_NAMES:
		shield_option.add_item(n)
	for n in WEAPON_NAMES:
		weapon_option.add_item(n)
	_load_appearance_controls(GameState.appearance)
	name_edit.text = GameState.character_name if GameState.character_name != "Wanderer" else ""

	_build_save_controls()
	begin_button.pressed.connect(_open_create)
	settings_button.pressed.connect(_open_settings)
	# One source for the credits (the end-credits roll reads the same list).
	(credits_panel.get_node("VBox/Text") as Label).text = Credits.as_text()
	credits_button.pressed.connect(_show_panel.bind(credits_panel))
	quit_button.pressed.connect(func() -> void: SaveManager.save_and_quit())
	create_back.pressed.connect(_show_main)
	credits_back.pressed.connect(_show_main)
	settings_panel.closed.connect(_show_main)
	enter_button.pressed.connect(_begin_adventure)
	name_edit.text_submitted.connect(func(_text: String) -> void: _begin_adventure())
	for c in [helmet_check, cape_check]:
		c.toggled.connect(func(_on: bool) -> void: _preview())
	for o in [shield_option, weapon_option]:
		o.item_selected.connect(func(_i: int) -> void: _preview())
	_show_main()
	knight.play("Idle")


func _process(delta: float) -> void:
	_t += delta
	pivot.rotation.y = sin(_t * 0.12) * 0.35
	knight.position.y = sin(_t * 0.8) * 0.04


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and not main_buttons.visible and not settings_panel.visible:
		_show_main()


func _show_main() -> void:
	main_buttons.visible = true
	$UI/Root/Version.visible = true
	create_panel.visible = false
	credits_panel.visible = false
	settings_panel.visible = false
	load_panel.visible = false
	memorial_panel.visible = false
	_confirm_delete = -1
	_refresh_saves()
	if continue_button.visible:
		continue_button.grab_focus()
	else:
		begin_button.grab_focus()


func _show_panel(panel: Control) -> void:
	main_buttons.visible = false
	$UI/Root/Version.visible = false        # the taller panels reach down over it
	panel.visible = true
	if panel == load_panel:
		_refresh_slot_rows()
	elif panel == memorial_panel:
		_refresh_memorial()
	elif panel == create_panel:
		name_edit.grab_focus()
		knight.play_once("Cheer", 0.2)
		get_tree().create_timer(knight.clip_length("Cheer")).timeout.connect(func() -> void:
			if is_instance_valid(knight):
				knight.play("Idle"))
	elif panel == credits_panel:
		credits_back.grab_focus()


func _open_settings() -> void:
	main_buttons.visible = false
	settings_panel.open()


func current_appearance() -> Dictionary:
	return {
		"helmet": helmet_check.button_pressed,
		"cape": cape_check.button_pressed,
		"shield": SHIELD_KEYS[shield_option.selected],
		"weapon": WEAPON_KEYS[weapon_option.selected],
	}


func _load_appearance_controls(a: Dictionary) -> void:
	helmet_check.set_pressed_no_signal(a.get("helmet", true))
	cape_check.set_pressed_no_signal(a.get("cape", true))
	shield_option.select(maxi(0, SHIELD_KEYS.find(a.get("shield", "round"))))
	weapon_option.select(maxi(0, WEAPON_KEYS.find(a.get("weapon", "1h_sword"))))
	knight.apply_options(a)


func _preview() -> void:
	var a := current_appearance()
	shield_option.disabled = a.weapon == "2h_sword"     # greatswords are two-handed
	knight.apply_options(a)


func _begin_adventure() -> void:
	if SceneLoader.is_loading():
		return
	var slot := slot_option.get_selected_id()
	SaveManager.delete_slot(slot)               # a new climber replaces whatever was there
	SaveManager.current_slot = slot
	SaveManager.last_saved_at = 0.0
	GameState.start_new_game(name_edit.text, current_appearance(), hardcore_check.button_pressed)
	GameState.enter_floor(1)


# --- Saves ---------------------------------------------------------------------------------

func _build_save_controls() -> void:
	continue_button = Button.new()
	continue_button.name = "ContinueButton"
	main_buttons.add_child(continue_button)
	main_buttons.move_child(continue_button, 0)
	continue_button.pressed.connect(_continue)
	load_button = Button.new()
	load_button.name = "LoadButton"
	load_button.text = "Load Game"
	main_buttons.add_child(load_button)
	main_buttons.move_child(load_button, begin_button.get_index() + 1)
	# Create panel: hardcore and the slot, above the Enter / Back buttons.
	var vbox := create_panel.get_node("VBox") as VBoxContainer
	var buttons_row := vbox.get_node("Buttons")
	hardcore_check = CheckBox.new()
	hardcore_check.name = "HardcoreCheck"
	hardcore_check.text = "Hardcore: one life. If you fall, this save is erased."
	vbox.add_child(hardcore_check)
	vbox.move_child(hardcore_check, buttons_row.get_index())
	var slot_row := HBoxContainer.new()
	slot_row.add_theme_constant_override("separation", 14)
	var slot_label := Label.new()
	slot_label.text = "Save slot"
	slot_label.theme_type_variation = &"HeaderSmall"
	slot_row.add_child(slot_label)
	slot_option = OptionButton.new()
	slot_option.name = "SlotOption"
	slot_option.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slot_option.item_selected.connect(func(_i: int) -> void: _update_slot_warning())
	slot_row.add_child(slot_option)
	vbox.add_child(slot_row)
	vbox.move_child(slot_row, buttons_row.get_index())
	slot_warning = Label.new()
	slot_warning.add_theme_color_override("font_color", Color(1.0, 0.7, 0.45))
	slot_warning.add_theme_font_size_override("font_size", 15)
	vbox.add_child(slot_warning)
	vbox.move_child(slot_warning, buttons_row.get_index())
	# Load panel, placed like the create panel.
	load_panel = PanelContainer.new()
	load_panel.name = "LoadPanel"
	load_panel.visible = false
	load_panel.position = Vector2(100, 330)
	load_panel.custom_minimum_size = Vector2(760, 0)
	create_panel.get_parent().add_child(load_panel)
	var lv := VBoxContainer.new()
	lv.add_theme_constant_override("separation", 14)
	load_panel.add_child(lv)
	var header := Label.new()
	header.text = "Load Game"
	header.theme_type_variation = &"HeaderMedium"
	lv.add_child(header)
	_slot_rows = VBoxContainer.new()
	_slot_rows.add_theme_constant_override("separation", 12)
	lv.add_child(_slot_rows)
	_load_back = Button.new()
	_load_back.text = "Back"
	_load_back.pressed.connect(_show_main)
	lv.add_child(_load_back)
	load_button.pressed.connect(_show_panel.bind(load_panel))
	_build_memorial()


func _build_memorial() -> void:
	memorial_button = Button.new()
	memorial_button.name = "MemorialButton"
	memorial_button.text = "The Memorial"
	main_buttons.add_child(memorial_button)
	main_buttons.move_child(memorial_button, settings_button.get_index())
	memorial_panel = PanelContainer.new()
	memorial_panel.name = "MemorialPanel"
	memorial_panel.visible = false
	memorial_panel.position = Vector2(100, 330)
	memorial_panel.custom_minimum_size = Vector2(820, 0)
	create_panel.get_parent().add_child(memorial_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	memorial_panel.add_child(v)
	var header := Label.new()
	header.text = "The Memorial"
	header.theme_type_variation = &"HeaderMedium"
	v.add_child(header)
	var sub := Label.new()
	sub.text = "Hardcore climbers who fell in the Spire. One life each; their names stay."
	sub.add_theme_font_size_override("font_size", 15)
	sub.add_theme_color_override("font_color", Color(0.75, 0.77, 0.82))
	v.add_child(sub)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(800, 300)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(scroll)
	memorial_list = VBoxContainer.new()
	memorial_list.name = "List"
	memorial_list.add_theme_constant_override("separation", 10)
	memorial_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(memorial_list)
	_memorial_back = Button.new()
	_memorial_back.text = "Back"
	_memorial_back.pressed.connect(_show_main)
	v.add_child(_memorial_back)
	memorial_button.pressed.connect(_show_panel.bind(memorial_panel))


## Fill the Memorial panel from disk, newest first.
func _refresh_memorial() -> void:
	for c in memorial_list.get_children():
		memorial_list.remove_child(c)
		c.queue_free()
	var names := SaveManager.memorial()
	for i in names.size():
		var e := names[i]
		var row := Label.new()
		row.name = "Fallen%d" % (i + 1)
		row.text = SaveManager.memorial_line(e)
		row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		row.add_theme_font_size_override("font_size", 16)
		row.add_theme_color_override("font_color", Color(0.92, 0.88, 0.8) if i % 2 == 0 else Color(0.82, 0.8, 0.76))
		memorial_list.add_child(row)
	if names.is_empty():
		var none := Label.new()
		none.text = "No names yet."
		memorial_list.add_child(none)
	_memorial_back.grab_focus()


## Show / hide Continue and Load Game to match what's on disk.
func _refresh_saves() -> void:
	var latest := SaveManager.latest_slot()
	continue_button.visible = latest >= 0
	if latest >= 0:
		var info := SaveManager.slot_info(latest)
		continue_button.text = "Continue  ·  %s, level %d" % [str(info.get("name", "?")), int(info.get("level", 1))]
	var any := false
	for i in SaveManager.SLOT_COUNT:
		any = any or SaveManager.has_save(i)
	load_button.visible = any
	memorial_button.visible = not SaveManager.memorial().is_empty()
	begin_button.text = "New Climber" if any else "Begin the Ascent"


func _continue() -> void:
	var latest := SaveManager.latest_slot()
	if latest >= 0 and not SceneLoader.is_loading():
		SaveManager.load_game(latest)


func _open_create() -> void:
	slot_option.clear()
	for i in SaveManager.SLOT_COUNT:
		var info := SaveManager.slot_info(i)
		var text := "Slot %d  ·  empty" % (i + 1)
		if info.has("damaged"):
			text = "Slot %d  ·  damaged save" % (i + 1)
		elif not info.is_empty():
			text = "Slot %d  ·  %s, level %d" % [i + 1, str(info.get("name", "?")), int(info.get("level", 1))]
		slot_option.add_item(text, i)
	var free := SaveManager.first_free_slot()
	slot_option.select(free if free >= 0 else 0)
	hardcore_check.button_pressed = false
	_update_slot_warning()
	_show_panel(create_panel)


func _update_slot_warning() -> void:
	var slot := slot_option.get_selected_id()
	slot_warning.text = "This replaces the climber saved in slot %d." % (slot + 1) if SaveManager.has_save(slot) else ""
	slot_warning.visible = slot_warning.text != ""


func _refresh_slot_rows() -> void:
	for c in _slot_rows.get_children():
		_slot_rows.remove_child(c)
		c.queue_free()
	var first: Button = null
	for i in SaveManager.SLOT_COUNT:
		var row := HBoxContainer.new()
		row.name = "Slot%d" % (i + 1)
		row.add_theme_constant_override("separation", 12)
		var label := Label.new()
		label.text = SaveManager.describe(i)
		label.custom_minimum_size = Vector2(500, 0)
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		label.add_theme_font_size_override("font_size", 16)
		row.add_child(label)
		var info := SaveManager.slot_info(i)
		var load_b := Button.new()
		load_b.name = "Load"
		load_b.text = "Load"
		load_b.disabled = info.is_empty() or info.has("damaged")
		load_b.pressed.connect(func() -> void:
			if not SceneLoader.is_loading():
				SaveManager.load_game(i))
		row.add_child(load_b)
		var del := Button.new()
		del.name = "Delete"
		del.text = "Confirm delete" if _confirm_delete == i else "Delete"
		del.disabled = not SaveManager.has_save(i)
		del.pressed.connect(_delete_pressed.bind(i))
		row.add_child(del)
		_slot_rows.add_child(row)
		if first == null and not load_b.disabled:
			first = load_b
	(first if first else _load_back).grab_focus()


## Delete needs two presses on the same slot.
func _delete_pressed(slot: int) -> void:
	if _confirm_delete != slot:
		_confirm_delete = slot
	else:
		_confirm_delete = -1
		SaveManager.delete_slot(slot)
		_refresh_saves()
	_refresh_slot_rows()
