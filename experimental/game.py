"""Interfaz Tkinter sencilla para las rondas del benchmark."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable

from PIL import Image, ImageTk


BACKGROUND = "#F3F8F2"
CARD = "#FFFFFF"
GREEN = "#6EAA83"
GREEN_DARK = "#4E8B67"
GREEN_LIGHT = "#D9EBDD"
TEXT = "#294A3A"
MUTED = "#718579"
PEACH = "#F7E1D8"
YELLOW = "#F5EAC2"


class RoundedButton(tk.Canvas):
    """Botón de lienzo con esquinas redondeadas y estilo pastel."""

    def __init__(
        self,
        parent,
        text: str,
        command: Callable[[], None],
        width: int = 210,
        height: int = 48,
        background: str = GREEN,
        foreground: str = "#FFFFFF",
        canvas_background: str = CARD,
        selected: bool = False,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=canvas_background,
            highlightthickness=0,
            borderwidth=0,
            takefocus=1,
        )
        self.command = command
        self.background_color = background
        self.foreground_color = foreground
        self.selected = selected
        self.enabled = True
        self.button_shape = self._draw_rounded_shape(width, height)
        self.button_text = self.create_text(
            width // 2,
            height // 2,
            text=text,
            fill=foreground,
            font=("Arial", 12, "bold"),
        )
        self.bind("<Button-1>", self._invoke)
        self.bind("<Return>", self._invoke)
        self._refresh()

    def _draw_rounded_shape(self, width: int, height: int) -> int:
        radius = min(height // 2, 24)
        points = [
            radius, 1, width - radius, 1,
            width - radius // 2, 1, width - 1, radius,
            width - 1, height - radius,
            width - radius // 2, height - 1, width - radius, height - 1,
            radius, height - 1,
            radius // 2, height - 1, 1, height - radius,
            1, radius, radius // 2, 1,
        ]
        return self.create_polygon(
            points,
            smooth=True,
            splinesteps=24,
            outline="",
        )

    def set_selected(self, selected: bool) -> None:
        self.selected = selected
        self._refresh()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self._refresh()

    def _refresh(self) -> None:
        fill = GREEN_DARK if self.selected else self.background_color
        text_fill = "#FFFFFF" if self.selected else self.foreground_color
        if not self.enabled:
            fill = "#D8E1D9"
            text_fill = "#839187"
        self.itemconfigure(self.button_shape, fill=fill)
        self.itemconfigure(self.button_text, fill=text_fill)
        self.configure(cursor="hand2" if self.enabled else "arrow")

    def _invoke(self, _event=None) -> str:
        if self.enabled:
            self.command()
        return "break"


def valid_participant_id(value: str) -> bool:
    """Acepta un identificador de participante compuesto solo por dígitos."""
    return bool(value) and value.isascii() and value.isdigit()


class ExperimentalGame:
    """Presenta inicio, calibración, rondas, confirmación y resultados."""

    def __init__(
        self,
        root: tk.Tk,
        on_calibrate: Callable[[str, str], None],
        on_start: Callable[[], None],
        on_training: Callable[[], None],
        on_attempt_response: Callable[[bool], None],
        on_mark_attempt: Callable[[], None],
        on_clear_data: Callable[[str], bool],
        marker_key: str,
        marker_alternate_key: str,
        training_key: str,
        on_training_retry: Callable[[], None],
        on_training_back: Callable[[], None],
    ) -> None:
        self.root = root
        self.on_calibrate = on_calibrate
        self.on_start = on_start
        self.on_training = on_training
        self.on_attempt_response = on_attempt_response
        self.on_mark_attempt = on_mark_attempt
        self.on_clear_data = on_clear_data
        self.marker_key = marker_key
        self.marker_alternate_key = marker_alternate_key
        self.training_key = training_key
        self.on_training_retry = on_training_retry
        self.on_training_back = on_training_back
        self.clear_confirmation_dialog: tk.Toplevel | None = None
        self._bind_marker_shortcuts()
        root.bind(training_key, self._training_key_pressed, add="+")
        self.participant_id = ""
        self.active_view = "home"
        self.current_phase: str | None = None

        root.title("TalkinEyes · Reto de parpadeo")
        root.geometry("1120x720")
        root.minsize(1120, 720)
        root.configure(bg=BACKGROUND)
        root.protocol("WM_DELETE_WINDOW", self._close_requested)
        self.on_close: Callable[[], None] | None = None
        self.glasses_var = tk.StringVar(value="")
        self.score = 0
        self.training_score = 0

        self._label(root, "TalkinEyes", 17, True).place(
            x=24, y=18, width=260, height=34
        )
        self._label(
            root,
            "Un pequeño reto para conocer tu parpadeo",
            10,
            False,
            MUTED,
        ).place(x=190, y=22, width=430, height=26)
        camera_card = tk.Frame(
            root,
            bg=CARD,
            highlightbackground=GREEN_LIGHT,
            highlightthickness=1,
        )
        camera_card.place(x=20, y=68, width=280, height=300)
        self._label(camera_card, "VISTA DE CÁMARA", 10, True, GREEN_DARK).place(
            x=12, y=8, width=256, height=24
        )
        self.camera_label = tk.Label(
            camera_card,
            text="Cámara inactiva",
            bg="#DCE9DF",
            fg=TEXT,
            width=28,
            height=9,
        )
        self.camera_label.place(x=15, y=38, width=250, height=188)
        self.status_label = tk.Label(
            camera_card,
            text="Introduce tus datos para iniciar.",
            anchor="w",
            bg=CARD,
            fg=TEXT,
            wraplength=248,
            justify="left",
        )
        self.status_label.place(x=15, y=234, width=250, height=54)
        self._camera_image: ImageTk.PhotoImage | None = None

        self.home_frame = tk.Frame(root, bg=BACKGROUND)
        self.home_frame.place(x=320, y=68, width=780, height=630)
        self._label(self.home_frame, "¡Empecemos!", 27, True).pack(pady=(36, 4))
        self._label(
            self.home_frame,
            "Una calibración breve y luego un reto tranquilo.",
            12,
            False,
            MUTED,
        ).pack(pady=(0, 18))
        home_card = tk.Frame(
            self.home_frame,
            bg=CARD,
            highlightbackground=GREEN_LIGHT,
            highlightthickness=1,
        )
        home_card.pack(padx=90, fill="x")
        self._label(home_card, "Número del participante", 13, True).pack(
            pady=(18, 7)
        )
        validate_command = (
            root.register(self._valid_participant_input),
            "%P",
        )
        self.participant_entry = tk.Entry(
            home_card,
            font=("Arial", 16),
            justify="center",
            validate="key",
            validatecommand=validate_command,
            relief="flat",
            bg="#F3F8F2",
            fg=TEXT,
            insertbackground=GREEN_DARK,
        )
        self.participant_entry.pack(ipady=9, ipadx=16)
        self._label(home_card, "¿Usas lentes?", 13, True).pack(pady=(14, 6))
        glasses_buttons = tk.Frame(home_card, bg=CARD)
        glasses_buttons.pack(pady=(0, 6))
        self.glasses_yes_button = self._button(
            glasses_buttons,
            "Sí, uso lentes",
            lambda: self._select_glasses("Sí"),
            width=165,
            background=GREEN_LIGHT,
            foreground=TEXT,
        )
        self.glasses_yes_button.pack(side="left", padx=7)
        self.glasses_no_button = self._button(
            glasses_buttons,
            "No uso lentes",
            lambda: self._select_glasses("No"),
            width=165,
            background=GREEN_LIGHT,
            foreground=TEXT,
        )
        self.glasses_no_button.pack(side="left", padx=7)
        self.input_error = tk.Label(
            home_card,
            text="",
            fg="#A34F45",
            bg=CARD,
            font=("Arial", 10),
        )
        self.input_error.pack(pady=6)
        self.calibrate_button = self._button(
            home_card,
            "Iniciar calibración",
            self._calibration_requested,
            width=250,
        )
        self.calibrate_button.pack(pady=(2, 18))
        self.clear_data_button = self._button(
            self.home_frame,
            "Borrar datos",
            self.request_clear_data,
            width=180,
            background=GREEN_LIGHT,
            foreground=TEXT,
            canvas_background=BACKGROUND,
        )
        self.clear_data_button.pack(pady=11)

        self.post_calibration_frame = tk.Frame(root, bg=BACKGROUND)
        self.post_calibration_frame.place_forget()
        self._label(self.post_calibration_frame, "¡Listo para jugar!", 27, True).pack(
            pady=(78, 12)
        )
        self._label(
            self.post_calibration_frame,
            "Puedes practicar primero o empezar la prueba.",
            12,
            False,
            MUTED,
        ).pack(pady=(0, 24))
        self._button(
            self.post_calibration_frame,
            "Entrenamiento",
            self._training_requested,
            width=270,
        ).pack(pady=9)
        self._button(
            self.post_calibration_frame,
            "Iniciar prueba",
            self.on_start,
            width=270,
        ).pack(pady=9)
        self._button(
            self.post_calibration_frame,
            "Borrar datos",
            self.request_clear_data,
            width=190,
            background=GREEN_LIGHT,
            foreground=TEXT,
        ).pack(pady=9)

        self.training_frame = tk.Frame(root, bg=BACKGROUND)
        self.training_frame.place_forget()
        self.training_instruction = self._label(
            self.training_frame,
            "Entrenamiento tranquilo",
            25,
            True,
        )
        self.training_instruction.pack(pady=(20, 4))
        self.training_mascot = self._make_rest_mascot(self.training_frame)
        self.training_mascot.pack(pady=2)
        self._label(
            self.training_frame,
            "Parpadea naturalmente",
            16,
            True,
            GREEN_DARK,
        ).pack(pady=2)
        self.training_status = self._label(self.training_frame, "", 13)
        self.training_status.pack(pady=3)
        self.training_score_badge, self.training_score_value = (
            self._make_score_badge(self.training_frame)
        )
        self.training_score_badge.pack(pady=3)
        self.training_countdown = self._label(
            self.training_frame,
            "",
            14,
            True,
            GREEN_DARK,
        )
        self.training_countdown.pack(pady=3)
        training_controls = tk.Frame(self.training_frame, bg=BACKGROUND)
        training_controls.pack(pady=4)
        self.training_retry_button = self._button(
            training_controls,
            "Reintentar",
            self.on_training_retry,
            width=145,
        )
        self.training_retry_button.pack(side="left", padx=7)
        self.training_back_button = self._button(
            training_controls,
            "Volver al menú",
            self.on_training_back,
            width=165,
            background=GREEN_LIGHT,
            foreground=TEXT,
        )
        self.training_back_button.pack(side="left", padx=7)
        self.training_retry_button.pack_forget()
        self.training_back_button.pack_forget()

        self.trial_frame = tk.Frame(root, bg=BACKGROUND)
        self.trial_frame.place_forget()
        self.trial_heading = self._label(self.trial_frame, "", 24, True)
        self.trial_heading.pack(pady=(22, 4))
        self.instruction_label = self._label(
            self.trial_frame,
            "",
            16,
            True,
            GREEN_DARK,
        )
        self.instruction_label.pack(pady=4)
        self.target_canvas = tk.Canvas(
            self.trial_frame,
            width=150,
            height=150,
            bg=BACKGROUND,
            highlightthickness=0,
        )
        self.target_id = self.target_canvas.create_oval(
            18, 18, 132, 132, fill=YELLOW, outline=GREEN, width=4
        )
        self.rest_mascot = self._make_rest_mascot(self.trial_frame)
        self.round_status = self._label(self.trial_frame, "", 13)
        self.round_status.pack(pady=4)
        self.score_badge, self.score_value = self._make_score_badge(
            self.trial_frame
        )
        self.score_badge.pack(pady=3)
        self.countdown_label = self._label(
            self.trial_frame,
            "",
            14,
            True,
            GREEN_DARK,
        )
        self.countdown_label.pack(pady=4)

        self.confirm_frame = tk.Frame(root, bg=BACKGROUND)
        self.confirm_frame.place_forget()
        self._label(
            self.confirm_frame,
            "¿Realizaste el intento?",
            24,
            True,
        ).pack(pady=(175, 20))
        buttons = tk.Frame(self.confirm_frame, bg=BACKGROUND)
        buttons.pack()
        self._button(
            buttons,
            "Sí",
            lambda: self.on_attempt_response(True),
            width=130,
        ).pack(side="left", padx=10)
        self._button(
            buttons,
            "No",
            lambda: self.on_attempt_response(False),
            width=130,
            background=GREEN_LIGHT,
            foreground=TEXT,
        ).pack(side="left", padx=10)

        self.results_frame = tk.Frame(root, bg=BACKGROUND)
        self.results_frame.place_forget()
        self._label(self.results_frame, "¡Buen trabajo!", 26, True).pack(
            pady=(48, 8)
        )
        self.results_label = tk.Label(
            self.results_frame,
            text="",
            justify="left",
            font=("Arial", 14),
            fg=TEXT,
            bg=CARD,
            padx=24,
            pady=20,
        )
        self.results_label.pack(pady=8)
        self._button(
            self.results_frame,
            "Volver al inicio",
            self.show_home,
            width=230,
        ).pack(pady=16)

        self._active_content: tk.Frame | None = self.home_frame
        self.active_view = "home"

    def _bind_marker_shortcuts(self) -> None:
        self.root.bind(self.marker_key, self._marker_key_pressed, add="+")
        self.root.bind(
            self.marker_alternate_key,
            self._marker_key_pressed,
            add="+",
        )

    @staticmethod
    def _label(
        parent,
        text: str,
        size: int = 12,
        bold: bool = False,
        foreground: str = TEXT,
    ) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            font=("Arial", size, "bold" if bold else "normal"),
            fg=foreground,
            bg=parent.cget("bg"),
        )

    @staticmethod
    def _button(
        parent,
        text: str,
        command: Callable[[], None],
        width: int = 210,
        background: str = GREEN,
        foreground: str = "#FFFFFF",
        canvas_background: str = CARD,
    ) -> RoundedButton:
        return RoundedButton(
            parent,
            text,
            command,
            width=width,
            background=background,
            foreground=foreground,
            canvas_background=canvas_background,
        )

    @staticmethod
    def _make_score_badge(parent) -> tuple[tk.Canvas, int]:
        badge = tk.Canvas(
            parent,
            width=94,
            height=94,
            bg=BACKGROUND,
            highlightthickness=0,
        )
        badge.create_oval(
            7, 7, 87, 87,
            fill=GREEN_LIGHT,
            outline=GREEN,
            width=3,
        )
        badge.create_text(
            47,
            31,
            text="SCORE",
            fill=GREEN_DARK,
            font=("Arial", 9, "bold"),
        )
        value_id = badge.create_text(
            47,
            56,
            text="0",
            fill=TEXT,
            font=("Arial", 23, "bold"),
        )
        return badge, value_id

    @staticmethod
    def _make_rest_mascot(parent) -> tk.Canvas:
        mascot = tk.Canvas(
            parent,
            width=230,
            height=150,
            bg=BACKGROUND,
            highlightthickness=0,
        )
        mascot.create_oval(20, 118, 210, 146, fill="#E4EFE4", outline="")
        mascot.create_oval(76, 43, 154, 121, fill="#B8DDBB", outline=GREEN, width=3)
        mascot.create_oval(98, 72, 105, 80, fill=TEXT, outline="")
        mascot.create_oval(125, 72, 132, 80, fill=TEXT, outline="")
        mascot.create_oval(84, 83, 96, 91, fill=PEACH, outline="")
        mascot.create_oval(134, 83, 146, 91, fill=PEACH, outline="")
        mascot.create_arc(
            102, 76, 128, 101,
            start=205,
            extent=130,
            style="arc",
            outline=GREEN_DARK,
            width=3,
        )
        mascot.create_oval(83, 28, 122, 54, fill=GREEN, outline="")
        mascot.create_oval(111, 28, 150, 54, fill="#91C89C", outline="")
        mascot.create_line(104, 49, 120, 35, fill=GREEN_DARK, width=2)
        mascot.create_line(126, 48, 139, 34, fill=GREEN_DARK, width=2)
        mascot.create_text(
            115,
            132,
            text="toma un respiro",
            fill=MUTED,
            font=("Arial", 10, "bold"),
        )
        return mascot

    def _select_glasses(self, value: str) -> None:
        self.glasses_var.set(value)
        self.glasses_yes_button.set_selected(value == "Sí")
        self.glasses_no_button.set_selected(value == "No")

    def set_status(self, text: str, error: bool = False) -> None:
        self.status_label.config(
            text=text,
            fg="#A34F45" if error else TEXT,
        )

    def show_calibration(self) -> None:
        self._show(self.home_frame)
        self.calibrate_button.set_enabled(False)
        self.clear_data_button.set_enabled(False)
        self.set_status("Mira al frente y sigue las instrucciones.")

    def show_home(self) -> None:
        self._show(self.home_frame)
        self.active_view = "home"
        self.input_error.config(text="")
        self.calibrate_button.set_enabled(True)
        self.clear_data_button.set_enabled(True)

    def show_post_calibration(self) -> None:
        self._show(self.post_calibration_frame)
        self.active_view = "activities"

    def show_training(self, duration_seconds: int) -> None:
        self.training_instruction.config(text="Entrenamiento tranquilo")
        self.training_status.config(text="")
        self.training_score = 0
        self.update_training_score(0)
        self.training_countdown.config(text=f"Tiempo: {duration_seconds} s")
        self.training_mascot.pack(pady=2)
        self.training_retry_button.pack_forget()
        self.training_back_button.pack_forget()
        self._show(self.training_frame)
        self.active_view = "training"

    def show_training_detected(self) -> None:
        self.training_status.config(text="¡Parpadeo detectado! Bien hecho.")
        self.training_countdown.config(text="")
        self.training_retry_button.pack_forget()
        self.training_back_button.pack_forget()

    def show_training_timeout(self) -> None:
        self.training_status.config(text="No se detectó. Puedes reintentar.")
        self.training_countdown.config(text="")
        self.training_retry_button.pack(side="left", padx=8)
        self.training_back_button.pack(side="left", padx=8)

    def show_training_countdown(self, seconds: int) -> None:
        self.training_countdown.config(text=f"Tiempo: {seconds} s")

    def finish_training(self) -> None:
        self.show_post_calibration()

    def show_countdown(self, seconds: int) -> None:
        self.countdown_label.config(text=f"Tiempo: {seconds} s")

    def show_trial(
        self,
        trial_number: int,
        total_trials: int,
        phase: str,
        duration_seconds: int,
    ) -> None:
        self._show(self.trial_frame)
        self.active_view = "trial"
        self.current_phase = phase
        self.trial_heading.config(
            text=f"Ronda {trial_number} de {total_trials}"
        )
        if phase == "intentional":
            self.instruction_label.config(text="¡Despierta la semillita!")
            self.target_canvas.itemconfig(
                self.target_id,
                fill=YELLOW,
                outline=GREEN,
            )
            self.target_canvas.pack(pady=12)
            self.rest_mascot.pack_forget()
            self.round_status.config(
                text=(
                    f"Facilitador: pulsa {self._marker_key_label()} o "
                    f"{self._marker_alternate_key_label()} justo antes. "
                    f"Tienes {duration_seconds} segundos."
                )
            )
        else:
            self.instruction_label.config(text="Pausa de descanso")
            self.target_canvas.pack_forget()
            self.rest_mascot.pack(pady=2)
            self.round_status.config(
                text="Descansa y parpadea con naturalidad."
            )
        self.countdown_label.config(text=f"Tiempo: {duration_seconds} s")

    def update_selection(
        self,
        phase: str,
        count: int,
        activate: bool,
        pre_attempt_count: int = 0,
        post_attempt_count: int = 0,
        score: int | None = None,
    ) -> None:
        self.update_score(count if score is None else score)
        if phase == "intentional":
            if activate:
                self.target_canvas.itemconfig(
                    self.target_id,
                    fill=GREEN,
                )
                self.round_status.config(text="¡La semillita despertó!")
            elif pre_attempt_count:
                self.round_status.config(
                    text=(
                        "Activaciones antes del marcador: "
                        f"{pre_attempt_count}."
                    )
                )
            elif post_attempt_count:
                self.round_status.config(
                    text=(
                        "Activaciones después del marcador: "
                        f"{post_attempt_count}."
                    )
                )
        else:
            self.round_status.config(
                text=f"¡Buen parpadeo! Score de la ronda: {count}"
            )

    def update_score(self, count: int) -> None:
        self.score = count
        self.score_badge.itemconfigure(self.score_value, text=str(count))

    def update_training_score(self, count: int) -> None:
        self.training_score = count
        self.training_score_badge.itemconfigure(
            self.training_score_value,
            text=str(count),
        )

    def reset_score(self) -> None:
        self.update_score(0)

    def show_attempt_marked(self, duration_seconds: int) -> None:
        self.round_status.config(
            text=f"Intento iniciado. Tienes {duration_seconds} segundos."
        )

    def show_attempt_confirmation(self) -> None:
        self._show(self.confirm_frame)
        self.active_view = "confirmation"

    def show_results(self, metrics: dict[str, int | float | None]) -> None:
        self._show(self.results_frame)
        self.active_view = "results"
        self.results_label.config(
            text="\n".join(
                [
                    f"Sensibilidad: {_format_ratio(metrics['sensitivity'])}",
                    f"Especificidad: {_format_ratio(metrics['specificity'])}",
                    f"Precisión: {_format_ratio(metrics['precision'])}",
                    f"Exactitud: {_format_ratio(metrics['accuracy'])}",
                    "Falsos positivos/min: "
                    f"{_format_number(metrics['false_positives_per_minute'])}",
                ]
            )
        )

    def show_error(self, message: str) -> None:
        self._show(self.home_frame)
        self.set_status(message, error=True)
        messagebox.showerror("TalkinEyes Experimental Benchmark", message)

    def request_clear_data(self) -> None:
        if self.clear_confirmation_dialog is not None:
            return
        participant_id = (
            self.participant_entry.get().strip()
            if self.active_view == "home"
            else self.participant_id
        )
        if not valid_participant_id(participant_id):
            messagebox.showinfo(
                "Borrar calibración",
                "Introduce el número del participante para borrar su calibración.",
            )
            return

        dialog = tk.Toplevel(self.root)
        self.clear_confirmation_dialog = dialog
        dialog.title("Borrar datos")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.protocol(
            "WM_DELETE_WINDOW",
            lambda: self._resolve_clear_data(
                dialog,
                participant_id,
                False,
            ),
        )
        tk.Label(
            dialog,
            text=(
                f"Se vaciará únicamente el JSON de calibración del "
                f"participante {participant_id}. Los resultados experimentales "
                "y otras calibraciones permanecerán intactos."
            ),
            wraplength=360,
            padx=20,
            pady=20,
        ).pack()
        buttons = tk.Frame(dialog)
        buttons.pack(pady=(0, 16))
        self._button(
            buttons,
            "Cancelar",
            lambda: self._resolve_clear_data(
                dialog,
                participant_id,
                False,
            ),
            width=130,
            background=GREEN_LIGHT,
            foreground=TEXT,
        ).pack(side="left", padx=8)
        self._button(
            buttons,
            "Confirmar",
            lambda: self._resolve_clear_data(
                dialog,
                participant_id,
                True,
            ),
            width=130,
        ).pack(side="left", padx=8)

    def _resolve_clear_data(
        self,
        dialog: tk.Toplevel,
        participant_id: str,
        confirmed: bool,
    ) -> None:
        self.clear_confirmation_dialog = None
        dialog.grab_release()
        dialog.destroy()
        if not confirmed:
            return
        if not self.on_clear_data(participant_id):
            return
        messagebox.showinfo(
            "Borrar calibración",
            f"Se vació data/profiles/participant_{participant_id}.json. "
            "Debes calibrarte nuevamente antes de iniciar otra prueba.",
        )

    def update_camera(self, image: Image.Image) -> None:
        self._camera_image = ImageTk.PhotoImage(image.resize((250, 188)))
        self.camera_label.config(image=self._camera_image, text="")

    def reset_camera(self) -> None:
        self._camera_image = None
        self.camera_label.config(image="", text="Cámara inactiva")

    def _calibration_requested(self) -> None:
        participant_id = self.participant_entry.get().strip()
        if not valid_participant_id(participant_id):
            self.input_error.config(text="Introduce solo números.")
            return
        glasses = self.glasses_var.get()
        if glasses not in {"Sí", "No"}:
            self.input_error.config(text="Selecciona si usas lentes.")
            return
        self.input_error.config(text="")
        self.participant_id = participant_id
        self.on_calibrate(participant_id, glasses)

    @staticmethod
    def _valid_participant_input(value: str) -> bool:
        return value == "" or (value.isascii() and value.isdigit())

    def _marker_key_pressed(self, _event: tk.Event) -> str:
        if self.active_view == "trial" and self.current_phase == "intentional":
            self.on_mark_attempt()
        return "break"

    def _training_key_pressed(self, _event: tk.Event) -> str:
        self._training_requested()
        return "break"

    def _training_requested(self) -> None:
        if self.active_view == "activities":
            self.on_training()

    def _marker_key_label(self) -> str:
        return self.marker_key.strip("<>")

    def _marker_alternate_key_label(self) -> str:
        return "ESPACIO"

    def _show(self, frame: tk.Frame) -> None:
        if self._active_content is not None:
            self._active_content.place_forget()
        frame.place(x=320, y=68, width=780, height=630)
        self._active_content = frame

    def _close_requested(self) -> None:
        if self.on_close is not None:
            self.on_close()
        else:
            self.root.destroy()


def _format_ratio(value: int | float | None) -> str:
    return "N/D" if value is None else f"{value:.1%}"


def _format_number(value: int | float | None) -> str:
    return "N/D" if value is None else f"{value:.2f}"
