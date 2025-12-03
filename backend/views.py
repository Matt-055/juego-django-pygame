from django.shortcuts import render, redirect
from django.http import StreamingHttpResponse
from django.conf import settings
from django.http import JsonResponse
from .models import Personaje
from .clases_certamen import Player, Pared
from .import cordenadas
import cv2
import numpy as np
import os
from .models import Muro
from random import randint
import time  # Añadido al inicio

def cargar_paredes(nivel=1):
    muros_db = Muro.objects.filter(nivel=nivel)
    paredes = []
    for m in muros_db:
        paredes.append(Pared(m.x, m.y, m.x1, m.y1, m.grosor))

    return paredes

# ----------------- Menú principal -----------------
def menu_principal(request):
    return render(request, 'menu.html')


# ----------------- Selección de personajes -----------------
def ListarPersonajesParaSeleccion(request):
    personajes = Personaje.objects.all()
    return render(request, 'seleccion_personaje.html', {'manzana': personajes})

def PersonajeSeleccionado(request, nombre):
    personaje = Personaje.objects.filter(nombre=nombre).first()
    if personaje:
        with cordenadas.lock:
            cordenadas.player_x = 50    #cordenadas iniciales pq al cambiar personaje se generaba donde estaba el anterior
            cordenadas.player_y = 400  
            cordenadas.player_obj = None
            cordenadas.nivel_actual = 1
            cordenadas.nivel_completado = False
        # Guardamos el personaje seleccionado en un txt
        ruta_personaje = os.path.join(settings.BASE_DIR, "backend", "personaje_seleccionado.txt")
        with open(ruta_personaje, "w") as f:
            f.write(personaje.nombre)
        return redirect('juego_en_linea')
    else:
        return render(request, 'personaje_seleccionado.html', {'personaje': None})

# ----------------- Vista del juego -----------------
def juego_en_linea(request):
    with cordenadas.lock:
        cordenadas.player_x = 50#para reesetear las cordenadas junto con la pagina
        cordenadas.player_y = 400
        cordenadas.player_obj = None
        cordenadas.nivel_actual = 1
        cordenadas.nivel_completado = False
    return render(request, "juego_en_linea.html")

def mover_personaje(request):
    direccion = request.GET.get('direccion', '')
    
    # --- COMANDO PARA RESETEAR ---
    if direccion == "resetear":
        with cordenadas.lock:
            cordenadas.player_x = 50
            cordenadas.player_y = 400
            cordenadas.power_x = 0
            cordenadas.power_y = 0
            cordenadas.nivel_completado = False
            
            if cordenadas.player_obj:
                cordenadas.player_obj.x = 50
                cordenadas.player_obj.y = 400
                cordenadas.player_obj.start_up = False
        
        return JsonResponse({
            'x': 50, 
            'y': 400,
            'powerup_tocado': False,
            'corona_alcanzada': False,
            'reset': True
        })
    
    with cordenadas.lock:
        nivel_actual = cordenadas.nivel_actual
        jugador = cordenadas.player_obj

        if jugador is None:
            return JsonResponse({'error': 'Jugador no inicializado'}, status=500)

        paredes = cargar_paredes(nivel_actual)

        corona_x = 1000 - 40 - 50
        corona_y = 500 - 40 - 50

        # Usar el nuevo método que detecta colisiones
        movimiento_ok, powerup_tocado, corona_alcanzada = jugador.mover(
            direccion=direccion, 
            muros=paredes,
            power_x=cordenadas.power_x,
            power_y=cordenadas.power_y,
            corona_x=corona_x,
            corona_y=corona_y
        )

        # Si tocó el power-up, resetear sus coordenadas
        if powerup_tocado:
            cordenadas.power_x = 0
            cordenadas.power_y = 0

        # Si alcanzó la corona
        if corona_alcanzada and not cordenadas.nivel_completado:
            cordenadas.nivel_completado = True

        # Actualizar posición global
        cordenadas.player_x = jugador.x
        cordenadas.player_y = jugador.y

    return JsonResponse({
        'x': jugador.x, 
        'y': jugador.y,
        'powerup_tocado': powerup_tocado,
        'corona_alcanzada': corona_alcanzada
    })

# ----------------- Generador de frames -----------------
def gen_frames():
    alto = 500
    ancho = 1000
    tamaño = 40

    # --- fondo ---
    ruta_fondo = os.path.join(os.path.dirname(__file__), "..", "media", "fondo.png")
    fondo = cv2.imread(ruta_fondo)
    if fondo is not None:
        fondo = cv2.resize(fondo, (ancho, alto))
    else:
        fondo = np.full((alto, ancho, 3), 255, dtype=np.uint8)

    # --- CORONA (meta) ---
    ruta_corona = os.path.join(os.path.dirname(__file__), "..", "media", "corona.jpg")
    corona = cv2.imread(ruta_corona)
    mask_corona = None
    
    if corona is not None:
        corona = cv2.resize(corona, (tamaño, tamaño))
        lower_white = np.array([250, 250, 250])
        upper_white = np.array([255, 255, 255])
        mask_corona = cv2.inRange(corona, lower_white, upper_white)
    
    corona_x = ancho - tamaño - 50
    corona_y = alto - tamaño - 50

    # --- power up ---
    ruta_powerup = os.path.join(os.path.dirname(__file__), "..", "media", "PowerUp.png")
    power_up = cv2.imread(ruta_powerup)
    
    # Inicializar
    powerup_activo = False
    
    if power_up is not None:
        power_up = cv2.resize(power_up, (tamaño, tamaño))
        
        # Solo generar nueva posición si power-up fue recolectado
        if cordenadas.power_x == 0 and cordenadas.power_y == 0:
            with cordenadas.lock:
                cordenadas.power_x = randint(50, ancho - tamaño - 50)
                cordenadas.power_y = randint(50, alto - tamaño - 50)
        
        # Solo mostrar si tiene coordenadas válidas
        if cordenadas.power_x > 0 and cordenadas.power_y > 0:
            powerup_activo = True
    
    with cordenadas.lock:
        nivel_actual = getattr(cordenadas, 'nivel_actual', 1)
    paredes = cargar_paredes(nivel_actual)

    # --- leer personaje desde el txt ---
    ruta_txt = os.path.join(os.path.dirname(__file__), "personaje_seleccionado.txt")
    with open(ruta_txt, "r") as f:
        nombre_personaje = f.read().strip()

    personaje = Personaje.objects.filter(nombre=nombre_personaje).first()
    ruta_imagen_personaje = personaje.imagen.path

    # --- crear Player global ---
    if cordenadas.player_obj is None:
        cordenadas.player_obj = Player(
            cordenadas.player_x,
            cordenadas.player_y,
            tamaño,
            ruta_imagen_personaje,
            os.path.join(os.path.dirname(__file__), "..", "media", "555.jpg")
        )

    jugador = cordenadas.player_obj

    # --- bucle de frames ---
    while True:
        # VERIFICAR SI NIVEL ESTÁ COMPLETADO
        with cordenadas.lock:
            nivel_completado_actual = cordenadas.nivel_completado
        
        if nivel_completado_actual:
            # Generar frame congelado
            frame_congelado = fondo.copy()
            
            # Paredes
            for pared in paredes:
                pared.crear_pared(frame_congelado)
            
            # Corona
            if corona is not None and mask_corona is not None:
                roi_corona = frame_congelado[corona_y:corona_y+tamaño, corona_x:corona_x+tamaño]
                roi_corona[mask_corona == 0] = corona[mask_corona == 0]
            
            # Jugador
            with cordenadas.lock:
                jugador.x = cordenadas.player_x
                jugador.y = cordenadas.player_y
            jugador.aparicion(frame_congelado)
            
            # Power up
            with cordenadas.lock:
                if powerup_activo and cordenadas.power_x > 0 and cordenadas.power_y > 0:
                    x = min(cordenadas.power_x, ancho - tamaño)
                    y = min(cordenadas.power_y, alto - tamaño)
                    frame_congelado[y:y+tamaño, x:x+tamaño] = power_up
            
            ret, buffer = cv2.imencode('.jpg', frame_congelado)
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            # Esperar un momento antes de verificar de nuevo
            time.sleep(0.1)
            continue
        
        # NIVEL NORMAL - generar frame normal
        frame = fondo.copy()

        # paredes
        for pared in paredes:
            pared.crear_pared(frame)

        # DIBUJAR CORONA con fondo transparente
        if corona is not None and mask_corona is not None:
            roi_corona = frame[corona_y:corona_y+tamaño, corona_x:corona_x+tamaño]
            roi_corona[mask_corona == 0] = corona[mask_corona == 0]

        # posición desde global
        with cordenadas.lock:
            jugador.x = cordenadas.player_x
            jugador.y = cordenadas.player_y

        # dibujar jugador
        jugador.aparicion(frame)

        # power up (solo si está activo y tiene coordenadas válidas)
        with cordenadas.lock:
            if powerup_activo and cordenadas.power_x > 0 and cordenadas.power_y > 0:
                x = min(cordenadas.power_x, ancho - tamaño)
                y = min(cordenadas.power_y, alto - tamaño)
                frame[y:y+tamaño, x:x+tamaño] = power_up

        # enviar frame
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

def cambiar_nivel(request):
    nuevo_nivel = request.GET.get('nivel', 1)
    try:
        nuevo_nivel = int(nuevo_nivel)
        with cordenadas.lock:
            cordenadas.nivel_actual = nuevo_nivel
            cordenadas.player_x = 50
            cordenadas.player_y = 400
            cordenadas.nivel_completado = False
            cordenadas.power_x = 0
            cordenadas.power_y = 0
            
            if cordenadas.player_obj:
                cordenadas.player_obj.x = 50
                cordenadas.player_obj.y = 400
        
        return JsonResponse({'success': True, 'nivel': nuevo_nivel})
    except:
        return JsonResponse({'success': False})
        
# ----------------- Streaming -----------------
def video_feed(request):
    return StreamingHttpResponse(gen_frames(),
                                 content_type='multipart/x-mixed-replace; boundary=frame')