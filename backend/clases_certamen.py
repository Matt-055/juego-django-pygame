import cv2
import numpy as np
from random import randint
import time


class Pared:
    def __init__(self,x,y,x1,y1,grosor=1):
        self.x= x
        self.y= y
        self.x1= x1
        self.y1= y1
        self.grosor=grosor
        
    def crear_pared(self,pantalla):
        cv2.line(pantalla,(self.x,self.y),(self.x1,self.y1),(0,0,0),self.grosor)
    def colicion(self, player_x, player_y, size):
        if self.x == self.x1:  # Pared vertical
            return (player_x + size > self.x and 
                    player_x < self.x + self.grosor and
                    player_y + size > min(self.y, self.y1) and
                    player_y < max(self.y, self.y1))            
        if self.y==self.y1:
            return (player_y + size > self.y and 
                    player_y < self.y + self.grosor and
                    player_x < max(self.x, self.x1) and 
                    player_x + size > min(self.x, self.x1))
            
            
class Player: #nueva version creada para que el movimiento fuera mas natural
    def __init__(self, x_inicial, y_inicial, size, imagen, imagen_powerup=None):
        self.x = x_inicial
        self.y = y_inicial
        self.start_up = False
        self.time_out = 0
        self.size = int(size)
        self.velocidad_powerup = 15

        # Imagen base
        self.imagen = cv2.imread(imagen)
        self.imagen = cv2.resize(self.imagen, (size, size))

        # Imagen con power up
        self.imagen_power = cv2.imread(imagen_powerup) if imagen_powerup else self.imagen
        if imagen_powerup:
            self.imagen_power = cv2.resize(self.imagen_power, (size, size))

        # Máscara anti fondo blanco
        lower_white = np.array([250, 250, 250])
        upper_white = np.array([255, 255, 255])
        self.mask = cv2.inRange(self.imagen, lower_white, upper_white)

    def aparicion(self, pantalla):
        roi = pantalla[self.y:self.y+self.size, self.x:self.x+self.size]
        if self.start_up:
            roi[self.mask == 0] = self.imagen_power[self.mask == 0]
        else:
            roi[self.mask == 0] = self.imagen[self.mask == 0]

    def activar_powerup(self):
        duracion = randint(3, 7)
        self.start_up = True
        self.time_out = time.time() + duracion

    def actualizar_powerup(self):
        if self.start_up and time.time() > self.time_out:
            self.start_up = False

    # ----------------------
    #     NUEVO MOVER
    # ----------------------
    def mover(self, direccion, muros=None, altura_pantalla=500, ancho_pantalla=1000, power_x=None, power_y=None, corona_x=None, corona_y=None):
        self.actualizar_powerup()

        velocidad = self.velocidad_powerup if self.start_up else 5

        prox_x = self.x
        prox_y = self.y

        if direccion == "derecha":
            prox_x += velocidad
        elif direccion == "izquierda":
            prox_x -= velocidad
        elif direccion == "arriba":
            prox_y -= velocidad
        elif direccion == "abajo":
            prox_y += velocidad

        if prox_x < 0 or prox_x + self.size > ancho_pantalla:
            return False, False, False  # (movimiento_ok, powerup_tocado, corona_alcanzada)
        if prox_y < 0 or prox_y + self.size > altura_pantalla:
            return False, False, False

        if muros:
            for muro in muros:
                if not self.start_up and muro.colicion(prox_x, prox_y, self.size):
                    return False, False, False

        # DETECTAR POWER-UP
        powerup_tocado = False
        if power_x is not None and power_y is not None and power_x > 0 and power_y > 0:
            if (prox_x < power_x + self.size and
                prox_x + self.size > power_x and
                prox_y < power_y + self.size and
                prox_y + self.size > power_y):
                powerup_tocado = True
                self.activar_powerup()

        # DETECTAR CORONA
        corona_alcanzada = False
        if corona_x is not None and corona_y is not None:
            if (prox_x < corona_x + self.size and
                prox_x + self.size > corona_x and
                prox_y < corona_y + self.size and
                prox_y + self.size > corona_y):
                corona_alcanzada = True

        self.x = prox_x
        self.y = prox_y
        return True, powerup_tocado, corona_alcanzada

        

        