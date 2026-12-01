import datetime
import flet as ft


class VistaEstudio(ft.Column):

    def __init__(self, page: ft.Page, db, al_cerrar):
        # Inicializamos la clase padre (ft.Column) con sus propiedades base
        super().__init__(
            visible=False,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.page_ref = page
        self.db = db
        self.al_cerrar = al_cerrar  # Función callback para volver al explorador

        # Estado interno exclusivo de la pantalla de estudio
        self.tarjetas = []
        self.indice = 0
        self.mostrando_pregunta = True

        # --- CONTROLES VISUALES ---
        self.texto_progreso = ft.Text(
            "Tarjeta 1 de 1", size=14, weight=ft.FontWeight.BOLD
        )
        self.etiqueta_lado = ft.Text(
            value="PREGUNTA",
            size=12,
            weight=ft.FontWeight.W_600,
            color=ft.Colors.BLUE_600,
        )
        self.texto_tarjeta = ft.Text(
            value="",
            size=20,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
            color=ft.Colors.BLUE_GREY_900,
        )

        # Selector de fecha exclusivo para reprogramar el recordatorio
        self.date_picker = ft.DatePicker(
            on_change=self.al_cambiar_fecha,
            first_date=datetime.datetime(2024, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
        )

        self.btn_reprogramar = ft.OutlinedButton(
            content="📅 Cambiar recordatorio",
            on_click=lambda e: self.page_ref.show_dialog(self.date_picker),
        )

        # Tarjeta interactiva central
        self.tarjeta_visual = ft.Container(
            width=330,
            height=260,
            bgcolor=ft.Colors.WHITE,
            border_radius=16,
            padding=20,
            alignment=ft.Alignment.CENTER,
            shadow=ft.BoxShadow(
                blur_radius=15,
                color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK),
                offset=ft.Offset(0, 5),
            ),
            on_click=self.voltear_tarjeta,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self.etiqueta_lado,
                    ft.Container(
                        content=self.texto_tarjeta,
                        expand=True,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Text(
                        "Toca la tarjeta para voltear",
                        size=11,
                        color=ft.Colors.GREY_500,
                    ),
                ],
            ),
        )

        # Armamos los controles hijos de esta vista (self.controls)
        self.controls = [
            ft.Row(
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        tooltip="Volver a carpetas",
                        on_click=lambda e: self.cerrar(),
                    ),
                    self.texto_progreso,
                ]
            ),
            ft.Container(expand=True),
            self.tarjeta_visual,
            ft.Container(height=15),
            self.btn_reprogramar,
            ft.Container(expand=True),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                controls=[
                    ft.OutlinedButton("⬅ Anterior", on_click=self.anterior),
                    ft.Button("Siguiente ➡", on_click=self.siguiente),
                ],
            ),
        ]

    # --- MÉTODOS DE COMPORTAMIENTO ---
    def iniciar(self, lista_tarjetas, indice_inicial=0):
        # Carga la lista de tarjetas y muestra esta vista
        self.tarjetas = list(lista_tarjetas)
        self.indice = indice_inicial
        self.visible = True
        self.actualizar_pantalla()

    def cerrar(self):
        # Oculta esta vista y ejecuta el callback hacia el explorador
        self.visible = False
        self.al_cerrar()

    def actualizar_pantalla(self):
        self.mostrando_pregunta = True
        t_id, preg, resp, fecha = self.tarjetas[self.indice]

        self.texto_progreso.value = (
            f"Tarjeta {self.indice + 1} de {len(self.tarjetas)}"
        )
        self.etiqueta_lado.value = "PREGUNTA"
        self.etiqueta_lado.color = ft.Colors.BLUE_600
        self.texto_tarjeta.value = preg
        self.tarjeta_visual.bgcolor = ft.Colors.WHITE
        self.btn_reprogramar.content = f"📅 Cambiar recordatorio ({fecha})"
        self.page_ref.update()

    def voltear_tarjeta(self, e):
        self.mostrando_pregunta = not self.mostrando_pregunta
        _, preg, resp, _ = self.tarjetas[self.indice]

        if self.mostrando_pregunta:
            self.etiqueta_lado.value = "PREGUNTA"
            self.etiqueta_lado.color = ft.Colors.BLUE_600
            self.texto_tarjeta.value = preg
            self.tarjeta_visual.bgcolor = ft.Colors.WHITE
        else:
            self.etiqueta_lado.value = "RESPUESTA"
            self.etiqueta_lado.color = ft.Colors.GREEN_700
            self.texto_tarjeta.value = resp
            self.tarjeta_visual.bgcolor = ft.Colors.GREEN_50

        self.tarjeta_visual.update()

    def anterior(self, e):
        if self.indice > 0:
            self.indice -= 1
            self.actualizar_pantalla()

    def siguiente(self, e):
        if self.indice < len(self.tarjetas) - 1:
            self.indice += 1
            self.actualizar_pantalla()

    def al_cambiar_fecha(self, e):
        if self.date_picker.value and self.tarjetas:
            fecha_nueva = self.date_picker.value.strftime("%Y-%m-%d")
            t_actual = self.tarjetas[self.indice]
            # Actualizamos en SQLite
            self.db.actualizar_fecha_tarjeta(t_actual[0], fecha_nueva)
            # Actualizamos en memoria
            self.tarjetas[self.indice] = (
                t_actual[0],
                t_actual[1],
                t_actual[2],
                fecha_nueva,
            )
            self.btn_reprogramar.content = (
                f"📅 Cambiar recordatorio ({fecha_nueva})"
            )
            self.btn_reprogramar.update()
