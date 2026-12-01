import datetime
import flet as ft


class VistaExplorador(ft.Column):

    def __init__(self, page: ft.Page, db, al_iniciar_estudio):
        super().__init__(expand=True)
        self.page_ref = page
        self.db = db
        self.al_iniciar_estudio = al_iniciar_estudio

        # Estado de navegación y formularios
        self.hoy_str = datetime.date.today().strftime("%Y-%m-%d")
        self.historial = [(None, "Mis Temas")]
        self.fecha_nueva_tarjeta = self.hoy_str

        # Variables temporales para saber qué elemento estamos editando/eliminando
        self.tarjeta_id_editar = None
        self.tarjeta_id_eliminar = None
        self.carpeta_id_eliminar = None

        # --- CONTROLES PRINCIPALES ---
        self.texto_ruta = ft.Text(
            value="Mis Temas",
            size=18,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLUE_GREY_900,
            expand=True,
        )
        self.btn_atras = ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            tooltip="Volver atrás",
            visible=False,
            on_click=lambda e: self.volver_atras(),
        )

        # NUEVO: Campo de búsqueda global en tiempo real
        self.campo_busqueda = ft.TextField(
            hint_text="Buscar pregunta o respuesta...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            height=45,
            content_padding=10,
            on_change=lambda e: self.cargar_contenido(),
            suffix=ft.IconButton(
                icon=ft.Icons.CLEAR,
                icon_size=16,
                tooltip="Limpiar búsqueda",
                on_click=self._limpiar_busqueda,
            ),
        )

        self.btn_recordatorios = ft.OutlinedButton(
            content="🔔 Recordatorios (0)",
            on_click=lambda e: self.estudiar_recordatorios(),
        )
        self.lista_elementos = ft.Column(
            spacing=10, scroll=ft.ScrollMode.AUTO, expand=True
        )

        # --- INICIALIZAR DIÁLOGOS ---
        self._configurar_dialogos()

        # --- ESTRUCTURA VISUAL DE LA VISTA ---
        self.controls = [
            ft.Row(controls=[self.btn_atras, self.texto_ruta]),
            self.campo_busqueda,
            self.btn_recordatorios,
            self.lista_elementos,
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                controls=[
                    ft.Button(
                        "Nueva Carpeta",
                        icon=ft.Icons.CREATE_NEW_FOLDER,
                        on_click=lambda e: self.page_ref.show_dialog(
                            self.dialogo_carpeta
                        ),
                    ),
                    ft.Button(
                        "Nueva Tarjeta",
                        icon=ft.Icons.ADD_CARD,
                        on_click=self.abrir_crear_tarjeta,
                    ),
                ],
            ),
        ]

    def _configurar_dialogos(self):
        # 1. DatePicker para nueva tarjeta
        self.date_picker = ft.DatePicker(
            on_change=self._cambiar_fecha_creacion,
            first_date=datetime.datetime(2024, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
        )

        # 2. Diálogo Nueva Carpeta
        self.campo_carpeta = ft.TextField(
            label="Nombre del tema o subtema", autofocus=True
        )
        self.dialogo_carpeta = ft.AlertDialog(
            title=ft.Text("Nueva Carpeta"),
            content=self.campo_carpeta,
            actions=[
                ft.TextButton(
                    "Cancelar", on_click=lambda e: self.page_ref.pop_dialog()
                ),
                ft.Button("Crear", on_click=self._guardar_carpeta),
            ],
        )

        # 3. Diálogo Nueva Tarjeta
        self.campo_pregunta = ft.TextField(
            label="Pregunta", multiline=True, min_lines=2
        )
        self.campo_respuesta = ft.TextField(
            label="Respuesta", multiline=True, min_lines=2
        )
        self.btn_fecha = ft.OutlinedButton(
            content=f"Recordatorio: {self.fecha_nueva_tarjeta}",
            icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page_ref.show_dialog(self.date_picker),
        )
        self.dialogo_tarjeta = ft.AlertDialog(
            title=ft.Text("Nueva Flashcard"),
            content=ft.Column(
                tight=True,
                controls=[
                    self.campo_pregunta,
                    self.campo_respuesta,
                    self.btn_fecha,
                ],
            ),
            actions=[
                ft.TextButton(
                    "Cancelar", on_click=lambda e: self.page_ref.pop_dialog()
                ),
                ft.Button("Guardar", on_click=self._guardar_tarjeta),
            ],
        )
            # 4. Diálogo Editar Tarjeta
        self.campo_edit_preg = ft.TextField(
            label="Pregunta", multiline=True, min_lines=2
        )
        self.campo_edit_resp = ft.TextField(
            label="Respuesta", multiline=True, min_lines=2
        )
        self.dialogo_editar = ft.AlertDialog(
            title=ft.Text("Editar Flashcard"),
            content=ft.Column(
                tight=True,
                controls=[self.campo_edit_preg, self.campo_edit_resp],
            ),
            actions=[
                ft.TextButton(
                    "Cancelar", on_click=lambda e: self.page_ref.pop_dialog()
                ),
                ft.Button("Guardar cambios", on_click=self._guardar_edicion),
            ],
        )

        # 5. Diálogo Eliminar Tarjeta
        self.dialogo_eliminar = ft.AlertDialog(
            title=ft.Text("¿Eliminar tarjeta?"),
            content=ft.Text("Esta acción no se puede deshacer."),
            actions=[
                ft.TextButton(
                    "Cancelar", on_click=lambda e: self.page_ref.pop_dialog()
                ),
                ft.Button(
                    "Eliminar",
                    bgcolor=ft.Colors.RED_600,
                    color=ft.Colors.WHITE,
                    on_click=self._confirmar_eliminacion,
                ),
            ],
        )

        # 6. Diálogo Eliminar Carpeta
        self.dialogo_eliminar_carpeta = ft.AlertDialog(
            title=ft.Text("¿Eliminar carpeta?"),
            content=ft.Text(
                "Se eliminarán también todas las subcarpetas y tarjetas que contiene. Esta acción no se puede deshacer."
            ),
            actions=[
                ft.TextButton(
                    "Cancelar", on_click=lambda e: self.page_ref.pop_dialog()
                ),
                ft.Button(
                    "Eliminar todo",
                    bgcolor=ft.Colors.RED_600,
                    color=ft.Colors.WHITE,
                    on_click=self._confirmar_eliminacion_carpeta,
                ),
            ],
        )

    # --- NAVEGACIÓN, BÚSQUEDA Y RENDERIZADO ---
    def _limpiar_busqueda(self, e):
        self.campo_busqueda.value = ""
        self.cargar_contenido()

    def entrar_carpeta(self, carpeta_id, nombre):
        self.historial.append((carpeta_id, nombre))
        self.cargar_contenido()

    def volver_atras(self):
        if len(self.historial) > 1:
            self.historial.pop()
            self.cargar_contenido()

    def cargar_contenido(self):
        self.lista_elementos.controls.clear()

        pendientes = self.db.obtener_recordatorios_hoy(self.hoy_str)
        self.btn_recordatorios.content = f"🔔 Recordatorios ({len(pendientes)})"

        # Revisamos si el usuario escribió algo en el buscador
        texto_busqueda = (self.campo_busqueda.value or "").strip()
        if texto_busqueda:
            self._mostrar_resultados_busqueda(texto_busqueda)
            self.page_ref.update()
            return

        carpeta_actual_id = self.historial[-1][0]
        self.texto_ruta.value = " / ".join([item[1] for item in self.historial])
        self.btn_atras.visible = len(self.historial) > 1

        # Dibujar subcarpetas
        for sub_id, sub_nombre in self.db.obtener_carpetas(
            padre_id=carpeta_actual_id
        ):
            self.lista_elementos.controls.append(
                ft.Container(
                    bgcolor=ft.Colors.WHITE,
                    padding=10,
                    border_radius=12,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Container(
                                expand=True,
                                padding=5,
                                on_click=lambda e, cid=sub_id, cnom=sub_nombre: self.entrar_carpeta(
                                    cid, cnom
                                ),
                                content=ft.Row(
                                    controls=[
                                        ft.Icon(
                                            ft.Icons.FOLDER,
                                            color=ft.Colors.AMBER_600,
                                        ),
                                        ft.Text(
                                            sub_nombre,
                                            size=16,
                                            weight=ft.FontWeight.W_500,
                                            expand=True,
                                        ),
                                    ]
                                ),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_size=20,
                                icon_color=ft.Colors.RED_600,
                                tooltip="Eliminar carpeta",
                                on_click=lambda e, cid=sub_id: self._abrir_eliminar_carpeta(
                                    cid
                                ),
                            ),
                        ],
                    ),
                )
            )
            # Dibujar tarjetas de la carpeta actual
        if carpeta_actual_id is not None:
            tarjetas = self.db.obtener_tarjetas_por_carpeta(carpeta_actual_id)
            if tarjetas:
                self.lista_elementos.controls.append(
                    ft.Text(
                        "Toca una tarjeta para estudiarla:",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.BLUE_GREY_600,
                    )
                )

            for idx, (t_id, preg, resp, fecha) in enumerate(tarjetas):
                self._agregar_item_tarjeta(tarjetas, idx, t_id, preg, resp, fecha)

        if not self.lista_elementos.controls:
            self.lista_elementos.controls.append(
                ft.Container(
                    padding=30,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "Esta carpeta está vacía.\nUsa los botones de abajo para agregar contenido.",
                        text_align=ft.TextAlign.CENTER,
                        color=ft.Colors.GREY_500,
                    ),
                )
            )

        self.page_ref.update()

    def _mostrar_resultados_busqueda(self, texto):
        self.texto_ruta.value = f"Resultados para '{texto}'"
        self.btn_atras.visible = False

        resultados = self.db.buscar_tarjetas(texto)
        if not resultados:
            self.lista_elementos.controls.append(
                ft.Container(
                    padding=30,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "No se encontraron tarjetas que coincidan con tu búsqueda.",
                        text_align=ft.TextAlign.CENTER,
                        color=ft.Colors.GREY_500,
                    ),
                )
            )
            return

        # Preparamos la lista limpia de 4 elementos para el modo estudio
        lista_estudio = [(r[0], r[1], r[2], r[3]) for r in resultados]
        for idx, (t_id, preg, resp, fecha, nombre_carpeta) in enumerate(resultados):
            self._agregar_item_tarjeta(
                lista_estudio, idx, t_id, preg, resp, fecha, carpeta=nombre_carpeta
            )

    def _agregar_item_tarjeta(
        self, lista_tarjetas, idx, t_id, preg, resp, fecha, carpeta=None
    ):
        # Método auxiliar reutilizable para dibujar cada tarjeta (en carpeta o en búsqueda)
        es_rec = fecha <= self.hoy_str
        subtitulo = (
            f"📁 {carpeta}  |  📅 {fecha}"
            if carpeta
            else (
                f"🔔 Recordatorio: {fecha}"
                if es_rec
                else f"📅 Recordatorio: {fecha}"
            )
        )

        self.lista_elementos.controls.append(
            ft.Container(
                bgcolor=ft.Colors.AMBER_50 if es_rec else ft.Colors.BLUE_50,
                padding=10,
                border_radius=10,
                border=ft.Border.all(
                    1, ft.Colors.AMBER_400 if es_rec else ft.Colors.BLUE_200
                ),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Container(
                            expand=True,
                            on_click=lambda e, l=lista_tarjetas, i=idx: self._abrir_estudio(
                                l, i
                            ),
                            content=ft.Column(
                                spacing=4,
                                controls=[
                                    ft.Text(
                                        preg,
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.BLUE_GREY_900,
                                    ),
                                    ft.Text(
                                        subtitulo,
                                        size=12,
                                        color=ft.Colors.BLUE_GREY_700,
                                    ),
                                ],
                            ),
                        ),
                        ft.Row(
                            spacing=0,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.EDIT,
                                    icon_size=18,
                                    icon_color=ft.Colors.BLUE_700,
                                    tooltip="Editar",
                                    on_click=lambda e, tid=t_id, p=preg, r=resp: self._abrir_editar(
                                        tid, p, r
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE,
                                    icon_size=18,
                                    icon_color=ft.Colors.RED_600,
                                    tooltip="Eliminar",
                                    on_click=lambda e, tid=t_id: self._abrir_eliminar(
                                        tid
                                    ),
                                ),
                            ],
                        ),
                    ],
                ),
            )
        )

    # --- ACCIONES DE CREACIÓN, EDICIÓN Y BORRADO ---
    def _cambiar_fecha_creacion(self, e):
        if self.date_picker.value:
            self.fecha_nueva_tarjeta = self.date_picker.value.strftime(
                "%Y-%m-%d"
            )
            self.btn_fecha.content = (
                f"Recordatorio: {self.fecha_nueva_tarjeta}"
            )
            self.btn_fecha.update()

    def _guardar_carpeta(self, e):
        nombre = self.campo_carpeta.value.strip()
        if nombre:
            self.db.crear_carpeta(nombre, padre_id=self.historial[-1][0])
            self.campo_carpeta.value = ""
            self.page_ref.pop_dialog()
            self.cargar_contenido()

    def _abrir_eliminar_carpeta(self, c_id):
        self.carpeta_id_eliminar = c_id
        self.page_ref.show_dialog(self.dialogo_eliminar_carpeta)

    def _confirmar_eliminacion_carpeta(self, e):
        if self.carpeta_id_eliminar is not None:
            self.db.eliminar_carpeta(self.carpeta_id_eliminar)
            self.page_ref.pop_dialog()
            self.cargar_contenido()
            self.page_ref.show_dialog(ft.SnackBar(ft.Text("Carpeta eliminada.")))

    def abrir_crear_tarjeta(self, e):
        if self.historial[-1][0] is None:
            self.page_ref.show_dialog(
                ft.SnackBar(
                    ft.Text("Entra primero a una carpeta para crear tarjetas.")
                )
            )
            return
        self.page_ref.show_dialog(self.dialogo_tarjeta)

    def _guardar_tarjeta(self, e):
        preg = self.campo_pregunta.value.strip()
        resp = self.campo_respuesta.value.strip()
        carpeta_id = self.historial[-1][0]
        if preg and resp and carpeta_id is not None:
            self.db.crear_tarjeta(
                carpeta_id, preg, resp, self.fecha_nueva_tarjeta
            )
            self.campo_pregunta.value = ""
            self.campo_respuesta.value = ""
            self.page_ref.pop_dialog()
            self.cargar_contenido()

    def _abrir_editar(self, t_id, preg, resp):
        self.tarjeta_id_editar = t_id
        self.campo_edit_preg.value = preg
        self.campo_edit_resp.value = resp
        self.page_ref.show_dialog(self.dialogo_editar)

    def _guardar_edicion(self, e):
        preg = self.campo_edit_preg.value.strip()
        resp = self.campo_edit_resp.value.strip()
        if preg and resp and self.tarjeta_id_editar is not None:
            self.db.actualizar_tarjeta(self.tarjeta_id_editar, preg, resp)
            self.page_ref.pop_dialog()
            self.cargar_contenido()
            self.page_ref.show_dialog(
                ft.SnackBar(ft.Text("Tarjeta actualizada."))
            )

    def _abrir_eliminar(self, t_id):
        self.tarjeta_id_eliminar = t_id
        self.page_ref.show_dialog(self.dialogo_eliminar)

    def _confirmar_eliminacion(self, e):
        if self.tarjeta_id_eliminar is not None:
            self.db.eliminar_tarjeta(self.tarjeta_id_eliminar)
            self.page_ref.pop_dialog()
            self.cargar_contenido()
            self.page_ref.show_dialog(ft.SnackBar(ft.Text("Tarjeta eliminada.")))

    def _abrir_estudio(self, lista_tarjetas, indice):
        self.visible = False
        self.al_iniciar_estudio(lista_tarjetas, indice)

    def estudiar_recordatorios(self):
        pendientes = self.db.obtener_recordatorios_hoy(self.hoy_str)
        if not pendientes:
            self.page_ref.show_dialog(
                ft.SnackBar(
                    ft.Text("¡No tienes recordatorios pendientes para hoy!")
                )
            )
            return
        lista_limpia = [(p[0], p[1], p[2], p[3]) for p in pendientes]
        self._abrir_estudio(lista_limpia, 0)
