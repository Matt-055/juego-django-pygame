import threading# no sabia que se podian usar hebras en python
player_obj = None
player_x = 50
player_y = 400
lock = threading.Lock()

power_x = 0
power_y = 0
nivel_completado = False
nivel_actual = 1
powerup_recolectado_time = 0 