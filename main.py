from database import BaseDatos
import flet as ft
from vista_estudio import VistaEstudio
from vista_explorador import VistaExplorador


def main(page: ft.Page):
    # 1. Configuración general de la ventana (tamaño tipo móvil)
    page.title = "Flashcards App"
    page.bgcolor = ft.Colors.BLUE_GREY_50
    page.padding = 20
    page.safe_area = True  # Evita que el contenido choque con la barra de estado de Android

    # 2. Inicializamos la conexión con la base de datos SQLite
    db = BaseDatos()

    # 3. Funciones puente (Callbacks) para alternar entre las dos vistas
    def volver_al_explorador():
        vista_explorador.visible = True
        vista_explorador.cargar_contenido()

    def ir_a_estudio(lista_tarjetas, indice_inicial=0):
        vista_estudio.iniciar(lista_tarjetas, indice_inicial)

    # 4. Instanciamos los módulos visuales pasándoles la página, la BD y su callback
    vista_explorador = VistaExplorador(
        page, db, al_iniciar_estudio=ir_a_estudio
    )
    vista_estudio = VistaEstudio(page, db, al_cerrar=volver_al_explorador)

    # 5. Agregamos ambas vistas a la página y cargamos el contenido inicial
    page.add(vista_explorador, vista_estudio)
    vista_explorador.cargar_contenido()


# Ejecutamos la aplicación usando la sintaxis moderna de Flet 1.0
ft.run(main)
