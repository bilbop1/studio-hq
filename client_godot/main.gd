extends Node3D

var camera := Camera3D.new()
var banner := Label.new()
var pending: Array[String] = []
var sync := HTTPRequest.new()
var reviewed: Array = []
var markers: Array[Label3D] = []
var feed := HTTPRequest.new()
var download := HTTPRequest.new()
var rooms := Node3D.new()
var endpoint := ""
var offices: Array = []
var screens: Array[VideoStreamPlayer] = []
var selected := -1
var active := -1
var cache := "user://review.ogv"


func _ready():
	add_child(camera)
	camera.position = Vector3(0, 1.7, 5)
	add_child(rooms)
	add_child(banner)
	banner.position = Vector2(16, 12)
	banner.add_theme_color_override("font_outline_color", Color.BLACK)
	banner.add_theme_constant_override("outline_size", 5)
	for request in [feed, download, sync]:
		add_child(request)
		request.max_redirects = 0
		request.timeout = 12
	feed.body_size_limit = 262144
	download.body_size_limit = 33554432
	sync.request_completed.connect(receive_sync)
	feed.request_completed.connect(receive)
	download.request_completed.connect(play_clip)
	var args := OS.get_cmdline_user_args()
	var port := "" if args.size() != 1 else args[0].get_slice(":", 2)
	if not port.is_valid_int() or port.length() > 5 or int(port) < 1 or int(port) > 65535:
		banner.text = "Pass the printed loopback URL after ++"
		return
	if args[0] != "http://127.0.0.1:" + str(int(port)):
		banner.text = "Use the exact loopback address"
		return
	endpoint = args[0]
	var timer := Timer.new()
	add_child(timer)
	timer.timeout.connect(refresh)
	timer.start(3)
	refresh()


func receive_sync(result, code, _headers, body):
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		banner.text = "Review sync offline"
		return
	var snapshot = JSON.parse_string(body.get_string_from_utf8())
	if snapshot is Dictionary and snapshot.get("reviewed") is Array:
		reviewed = snapshot.reviewed
		update_markers()
		call_deferred("send_pending")


func send_pending():
	if pending.is_empty() or sync.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var project = pending.pop_front()
	var payload = JSON.stringify({"name": project, "reviewed": project not in reviewed})
	sync.request(endpoint + "/api/hq/sync", ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload)


func update_markers():
	for i in markers.size():
		markers[i].text = "Reviewed" if offices[i].name in reviewed else "Pending"


func refresh():
	if sync.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
		sync.request(endpoint + "/api/hq/sync")
	if feed.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
		feed.request(endpoint + "/projects")


func receive(result, code, _headers, body):
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		banner.text = "Feed offline. Retrying..."
		return
	var rows = JSON.parse_string(body.get_string_from_utf8())
	if not rows is Array or rows.is_empty():
		banner.text = "Invalid project list"
		return
	if rows == offices:
		if banner.text.begins_with("Feed offline"):
			controls()
		return
	stop_clip()
	offices = rows
	rooms.queue_free()
	rooms = Node3D.new()
	add_child(rooms)
	screens.clear()
	markers.clear()
	box(Vector3((rows.size()-1)*4, -0.1, 2), Vector3(rows.size()*8, 0.2, 11), Color("273646"))
	for i in rows.size():
		office(i, rows[i])
	update_markers()
	print("Offices built: ", screens.size())
	controls()


func controls():
	banner.text = "WASD move   Arrows look   E play or stop nearest preview   R reviewed   Esc exit"


func box(at: Vector3, size: Vector3, color: Color):
	var block := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = size
	block.mesh = shape
	var surface := StandardMaterial3D.new()
	surface.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	surface.albedo_color = color
	block.material_override = surface
	block.position = at
	rooms.add_child(block)
	return block


func sign_at(at: Vector3, words: String, height: int):
	var sign := Label3D.new()
	sign.position = at
	sign.text = words
	sign.font_size = height
	sign.pixel_size = 0.004
	sign.width = 620
	sign.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	rooms.add_child(sign)
	return sign


func office(i: int, row: Dictionary):
	var x := i * 8
	var accent := Color.from_hsv(fmod(0.48 + i * 0.17, 1.0), 0.58, 0.88)
	box(Vector3(x, 2, -3), Vector3(8, 4, 0.2), Color("172535"))
	for side in [-1, 1]:
		box(Vector3(x + side * 3.9, 2, -0.5), Vector3(0.16, 4, 5), Color("35485b"))
	box(Vector3(x, 3.9, -2.87), Vector3(7.7, 0.1, 0.03), accent)
	box(Vector3(x - 2.1, 1.8, -2.8), Vector3(2.9, 3, 0.1), Color("304355"))
	sign_at(Vector3(x - 2.1, 2.7, -2.70), "%02d  %s" % [i + 1, row.name], 46)
	sign_at(Vector3(x - 2.1, 1.5, -2.70), row.status, 36)
	markers.append(sign_at(Vector3(x - 2.1, 0.53, -2.70), "", 32))
	var screen = box(Vector3(x + 1.45, 1.9, -2.8), Vector3(3.84, 2.16, 0.08), Color.BLACK)
	var view := SubViewport.new()
	view.size = Vector2i(640, 360)
	view.disable_3d = true
	rooms.add_child(view)
	var player := VideoStreamPlayer.new()
	player.expand = true
	player.size = Vector2(640, 360)
	player.volume_db = -80
	view.add_child(player)
	screens.append(player)
	screen.material_override.albedo_color = Color.WHITE
	screen.material_override.albedo_texture = view.get_texture()
	sign_at(Vector3(x + 1.45, 0.53, -2.70), "No preview" if row.video == "" else "E   Review", 34)


func stop_clip():
	download.cancel_request()
	if active >= 0:
		screens[active].stop()
		screens[active].stream = null
	active = -1
	if FileAccess.file_exists(cache):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(cache))


func play_clip(result, code, _headers, body):
	if active < 0:
		return
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		stop_clip()
		banner.text = "Preview unavailable"
		return
	var file := FileAccess.open(cache, FileAccess.WRITE)
	if file == null:
		stop_clip()
		banner.text = "Cannot save preview"
		return
	file.store_buffer(body)
	file.close()
	var stream := VideoStreamTheora.new()
	stream.file = cache
	screens[active].stream = stream
	screens[active].play()
	controls()


func _input(event):
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_R and selected >= 0 and selected < offices.size():
		pending.append(offices[selected].name)
		send_pending()
	if event.is_action_pressed("ui_cancel"):
		get_tree().quit()
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_E and selected >= 0 and selected < offices.size():
		var previous := active
		stop_clip()
		controls()
		if previous != selected and offices[selected].video != "":
			active = selected
			banner.text = "Loading preview..."
			download.request(endpoint + offices[selected].video)


func _process(delta):
	if offices.is_empty():
		selected = -1
		return
	camera.rotation.y += Input.get_axis("ui_right", "ui_left") * delta * 1.8
	camera.rotation.x = clampf(camera.rotation.x + Input.get_axis("ui_down", "ui_up") * delta, -1, 1)
	var dx := int(Input.is_key_pressed(KEY_D)) - int(Input.is_key_pressed(KEY_A))
	var dz := int(Input.is_key_pressed(KEY_S)) - int(Input.is_key_pressed(KEY_W))
	var step := Vector3(dx, 0, dz).normalized().rotated(Vector3.UP, camera.rotation.y)
	var pos := camera.position + step * minf(delta, 0.1) * 5
	pos.x = clampf(pos.x, -3.5, (offices.size()-1)*8 + 3.5)
	pos.z = clampf(pos.z, -2.1, 7)
	if pos.z < 2.3:
		var center := roundf(camera.position.x / 8) * 8
		pos.x = clampf(pos.x, center - 3.5, center + 3.5)
	camera.position = pos
	selected = roundi(pos.x / 8)


func _exit_tree():
	stop_clip()
