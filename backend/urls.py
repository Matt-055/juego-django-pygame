from django.urls import path
from .views import menu_principal, ListarPersonajesParaSeleccion, PersonajeSeleccionado, juego_en_linea, video_feed,mover_personaje,cambiar_nivel

urlpatterns = [
    path('', menu_principal, name='menu_principal'),
    path('seleccion-personaje/', ListarPersonajesParaSeleccion, name='seleccion_personaje'),
    path('personaje/<str:nombre>/', PersonajeSeleccionado, name='personaje_seleccionado'),
    path('juego/', juego_en_linea, name='juego_en_linea'),
    path('video_feed/', video_feed, name='video_feed'),
    path('mover/', mover_personaje, name='mover_personaje'),
    path('cambiar_nivel/', cambiar_nivel, name='cambiar_nivel'),
]
