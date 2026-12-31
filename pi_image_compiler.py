"""Compile an image using digits of pi as the basis for RGB colors."""

from __future__ import annotations

import math
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image


C3_OVER_24 = 10_939_058_860_032_000
GUARD_DIGITS = 10


def _chudnovsky_split(start: int, end: int) -> tuple[int, int, int]:
    """Return P, Q, and T for the Chudnovsky sum over [start, end)."""
    if end - start == 1:
        if start == 0:
            return 1, 1, 13_591_409

        p = (6 * start - 5) * (2 * start - 1) * (6 * start - 1)
        q = start**3 * C3_OVER_24
        t = p * (13_591_409 + 545_140_134 * start)
        if start & 1:
            t = -t
        return p, q, t

    middle = (start + end) // 2
    p_left, q_left, t_left = _chudnovsky_split(start, middle)
    p_right, q_right, t_right = _chudnovsky_split(middle, end)
    return (
        p_left * p_right,
        q_left * q_right,
        t_left * q_right + p_left * t_right,
    )


def _integer_to_decimal(value: int) -> str:
    """Convert a large integer without relying on Python's digit-string limit."""
    if value == 0:
        return "0"

    chunks: list[int] = []
    while value:
        value, remainder = divmod(value, 1_000_000_000)
        chunks.append(remainder)
    return str(chunks[-1]) + "".join(f"{part:09d}" for part in reversed(chunks[:-1]))


def pi_digits(count: int) -> str:
    """Generate the first `count` digits of pi, starting with the leading 3."""
    if count < 1:
        return ""

    decimal_places = count - 1
    terms = decimal_places // 14 + 2
    p, q, t = _chudnovsky_split(0, terms)

    scale = 10 ** (decimal_places + GUARD_DIGITS)
    sqrt_scaled = math.isqrt(10_005 * scale * scale)
    pi_scaled = (426_880 * sqrt_scaled * q) // t
    pi_integer = pi_scaled // (10**GUARD_DIGITS)
    return _integer_to_decimal(pi_integer)[:count]


def _nearest_digit_multiples() -> list[list[int]]:
    """Build a lookup table of the closest valid multiple for each digit and intensity."""
    table: list[list[int]] = []
    for digit in range(10):
        possible_values = [0] if digit == 0 else list(range(0, 256, digit))
        table.append(
            [min(possible_values, key=lambda value: (abs(value - target), value)) for target in range(256)]
        )
    return table


COLOR_LOOKUP = _nearest_digit_multiples()


def compile_image(source_path: str, output_path: str, report_progress) -> tuple[int, int]:
    """Generate a PNG with the same dimensions as the source image."""
    source_file = Path(source_path).resolve()
    output_file = Path(output_path).resolve()
    if source_file == output_file:
        raise ValueError("Choose an output file different from the source image.")

    with Image.open(source_file) as opened:
        source = opened.convert("RGB")

    width, height = source.size
    pixel_count = width * height
    digits = pi_digits(pixel_count * 3)
    source_pixels = source.load()
    result = Image.new("RGB", source.size)
    result_pixels = result.load()
    update_every = max(1, pixel_count // 100)

    for index in range(pixel_count):
        x = index % width
        y = index // width
        red, green, blue = source_pixels[x, y]
        digit_index = index * 3
        result_pixels[x, y] = (
            COLOR_LOOKUP[ord(digits[digit_index]) - 48][red],
            COLOR_LOOKUP[ord(digits[digit_index + 1]) - 48][green],
            COLOR_LOOKUP[ord(digits[digit_index + 2]) - 48][blue],
        )
        if index % update_every == 0 or index + 1 == pixel_count:
            report_progress(index + 1, pixel_count)

    result.save(output_file, format="PNG")
    return width, height


class PiImageCompiler:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Pi Image Compiler")
        self.root.minsize(540, 270)
        self.messages: queue.Queue[tuple] = queue.Queue()
        self.image_path: str | None = None

        main = ttk.Frame(root, padding=20)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="Pi Image Compiler", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(
            main,
            text=(
                "Each pixel uses three consecutive digits of pi (R, G, and B). For each channel, "
                "the app chooses the integer multiple of its digit that is closest to the original color."
            ),
            wraplength=490,
            justify="left",
        ).pack(anchor="w", pady=(8, 14))

        self.file_label = ttk.Label(main, text="No image selected.", wraplength=490)
        self.file_label.pack(anchor="w", pady=(0, 10))

        actions = ttk.Frame(main)
        actions.pack(anchor="w")
        self.select_button = ttk.Button(actions, text="Choose image…", command=self.select_image)
        self.select_button.pack(side="left")
        self.compile_button = ttk.Button(actions, text="Generate PNG…", command=self.start_compile, state="disabled")
        self.compile_button.pack(side="left", padx=(8, 0))

        self.progress = ttk.Progressbar(main, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(18, 6))
        self.status = ttk.Label(main, text="Digits start with 3: 3, 1, 4, 1, 5…")
        self.status.pack(anchor="w")

    def select_image(self) -> None:
        selected = filedialog.askopenfilename(
            title="Choose an image",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff *.webp"),
                ("All files", "*.*"),
            ],
        )
        if not selected:
            return

        try:
            with Image.open(selected) as image:
                width, height = image.size
        except Exception as error:
            messagebox.showerror("Could not open image", f"The selected image could not be opened.\n\n{error}")
            return

        self.image_path = selected
        self.file_label.config(text=f"{Path(selected).name} — {width} × {height} pixels")
        self.compile_button.config(state="normal")
        self.progress["value"] = 0
        self.status.config(text=f"The app will calculate {width * height * 3:,} digits of pi.")

    def start_compile(self) -> None:
        if not self.image_path:
            return

        default_name = f"{Path(self.image_path).stem}_pi.png"
        output_path = filedialog.asksaveasfilename(
            title="Save compiled image",
            initialfile=default_name,
            defaultextension=".png",
            filetypes=[("PNG image", "*.png")],
        )
        if not output_path:
            return

        self.select_button.config(state="disabled")
        self.compile_button.config(state="disabled")
        self.status.config(text="Calculating pi and generating the image…")
        self.progress["value"] = 0

        def report(done: int, total: int) -> None:
            self.messages.put(("progress", done, total))

        def work() -> None:
            try:
                dimensions = compile_image(self.image_path or "", output_path, report)
                self.messages.put(("done", output_path, dimensions))
            except Exception as error:
                self.messages.put(("error", str(error)))

        threading.Thread(target=work, daemon=True).start()
        self.root.after(100, self.poll_messages)

    def poll_messages(self) -> None:
        active = True
        while True:
            try:
                message = self.messages.get_nowait()
            except queue.Empty:
                break

            if message[0] == "progress":
                _, done, total = message
                percent = done * 100 / total
                self.progress["value"] = percent
                self.status.config(text=f"Processing pixels: {percent:.0f}%")
            elif message[0] == "done":
                _, output_path, (width, height) = message
                self.progress["value"] = 100
                self.status.config(text=f"Done: {width} × {height} pixels")
                messagebox.showinfo("Image ready", f"PNG saved to:\n{output_path}")
                active = False
            elif message[0] == "error":
                _, error = message
                self.status.config(text="The image could not be compiled.")
                messagebox.showerror("Could not generate PNG", error)
                active = False

        if active:
            self.root.after(100, self.poll_messages)
        else:
            self.select_button.config(state="normal")
            self.compile_button.config(state="normal" if self.image_path else "disabled")


def main() -> None:
    root = tk.Tk()
    PiImageCompiler(root)
    root.mainloop()


if __name__ == "__main__":
    main()
