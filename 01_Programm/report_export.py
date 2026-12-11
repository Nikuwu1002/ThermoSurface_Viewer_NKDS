"""Metadata, image capture, and collision-safe PNG/PDF report writing."""

import json
import os
import tempfile
import textwrap
import zlib
from dataclasses import asdict, is_dataclass
from pathlib import Path

import numpy as np
from PIL import Image

import diagram_axes
import reduced_quantities as rq
from diagram_registry import DIAGRAMS
from thermo_state import SOURCE_AXIS_UNITS


_CRITICAL_FIELDS = {
    "pvt": (("Tc", "K"), ("pc", "Pa"), ("vc", "m³/mol")),
    "pht": (("Tc", "K"), ("pc", "Pa"), ("hc", "J/kg")),
    "pst": (("Tc", "K"), ("pc", "Pa"), ("sc", "J/(kg K)")),
    "hsp": (("hc", "J/kg"), ("sc", "J/(kg K)"), ("pc", "Pa")),
    "uvt": (("Tc", "K"), ("vc", "m³/mol"), ("uc", "J/kg")),
    "gpt": (("Tc", "K"), ("pc", "Pa"), ("gc", "J/kg")),
    "fvt": (("Tc", "K"), ("vc", "m³/mol"), ("fc", "J/kg")),
}


def _jsonable(value):
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _jsonable(value.to_dict())
    if is_dataclass(value):
        return _jsonable(asdict(value))
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(item) for item in value]
    if isinstance(value, np.ndarray):
        return _jsonable(value.tolist())
    if isinstance(value, np.generic):
        return _jsonable(value.item())
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return repr(value)


def _point_display_data(viewport, point):
    source = {index: xyz for index, xyz, _color in getattr(viewport, "_markers", ())}
    projected = {index: xyz for index, xyz, _color in getattr(viewport, "_projected_markers", ())}
    index = point.selection_index
    if index in source:
        role, position = "source", source[index]
    elif index in projected:
        role, position = "projection", projected[index]
    else:
        role, position = "not displayed", None
    visible = position is not None
    if visible:
        visible = bool(viewport.point_in_manual_view(position))
    return {
        "display_role": role,
        "display_xyz": _jsonable(position),
        "visible_in_viewport": visible,
    }


def build_report_metadata(viewport, selected_points):
    """Capture report data from the currently displayed result and viewport state."""
    key = viewport.result_key
    data = viewport.daten
    if key is None or data is None or not isinstance(data.get("_calculation_snapshot"), dict):
        raise ValueError("The displayed result has no effective calculation-parameter snapshot.")

    critical_names = _CRITICAL_FIELDS[viewport.diagram_id]
    critical_point = data.get("critical_point")
    critical = {}
    if critical_point is not None:
        critical = {
            name: {"value": _jsonable(value), "unit": unit}
            for (name, unit), value in zip(critical_names, critical_point)
        }

    axes = []
    for index, axis in enumerate(diagram_axes.axes_for(viewport.diagram_id)):
        scale, offset = diagram_axes.display_transform(viewport.diagram_id, index, data)
        axes.append({
            "key": axis.key,
            "name": axis.name,
            "unit": diagram_axes.axis_unit(axis),
            "display_scale": scale,
            "display_offset": offset,
            "quantity_mode": rq.active_mode(),
            "transform": diagram_axes.axis_scale(viewport.diagram_id, index, data),
        })

    source_markers = {index for index, _xyz, _color in getattr(viewport, "_markers", ())}
    projected_markers = {index for index, _xyz, _color in getattr(viewport, "_projected_markers", ())}
    points = []
    for point in selected_points:
        points.append({
            "selection_index": point.selection_index,
            "selection_order": point.selection_order,
            "source_diagram": point.source_diagram,
            "state_id": point.state_id,
            "original": _jsonable(point.original),
            "state": _jsonable(point.state),
            "missing_state_fields": point.state.missing_fields(),
            "original_units": {key: SOURCE_AXIS_UNITS.get(key, "not available") for key in point.original},
            **_point_display_data(viewport, point),
        })

    result_id = "|".join((str(key.fluid), str(key.diagram_id), str(key.model),
                          str(key.solver_version), str(key.params_hash)))
    display = {
        "effective_layers": _jsonable(viewport.effective_layers()),
        "axes": axes,
        "pressure_axis": data.get("pressure_axis"),
        "view_state": {
            "enabled": bool(viewport.view_state.enabled),
            "bounds_si": _jsonable(viewport.view_state.bounds_si),
            "manual_box_display": _jsonable(viewport.manual_box()),
        },
        "camera": _jsonable(viewport.camera_state()),
        "grid_on": bool(viewport.grid_on),
        "isoline_labels": {
            "selected": _jsonable(sorted(getattr(viewport, "_isoline_label_selection", ()))),
            "visible": any(actor.visibility for actor in getattr(viewport, "_isoline_label_actors", ())),
        },
        "tangent": {
            "data": _jsonable(getattr(viewport, "_tangent_data", None)),
            "visible": any(actor.visibility for actor in getattr(viewport, "_tangent_actors", ())),
        },
        "source_marker_indices": sorted(source_markers),
        "projected_marker_indices": sorted(projected_markers),
    }
    return _jsonable({
        "fluid": key.fluid,
        "diagram_id": viewport.diagram_id,
        "diagram_label": DIAGRAMS.get(viewport.diagram_id).label,
        "result": {
            "id": result_id,
            "model": key.model,
            "solver_version": key.solver_version,
            "params_hash": key.params_hash,
        },
        "critical_data": {
            "meta": data.get("meta", {}),
            "critical_point": critical,
        },
        "calculation_parameters": data["_calculation_snapshot"],
        "generated_raster": data.get("raster"),
        "isoline_report": data.get("isoline_report"),
        "display": display,
        "points": points,
        "points_note": None if points else "Keine Vergleichspunkte ausgewählt",
    })


def capture_viewport_png(viewport, scale=3):
    """Capture the existing active renderer without rebuilding it from calculation data."""
    scale = int(scale)
    if scale < 1:
        raise ValueError("Capture scale must be a positive integer.")
    width_value = viewport.plotter.width
    height_value = viewport.plotter.height
    width = max(1, int(width_value() if callable(width_value) else width_value))
    height = max(1, int(height_value() if callable(height_value) else height_value))
    image = np.asarray(viewport.plotter.screenshot(
        return_img=True, window_size=(width * scale, height * scale)))
    if image.ndim != 3 or image.shape[2] not in (3, 4) or not image.shape[0] or not image.shape[1]:
        raise ValueError("The active viewport returned an invalid screenshot.")
    return image


def _write_pdf(path, image, metadata):
    height, width = image.shape[:2]
    components = image.shape[2]
    raw_pixels = np.ascontiguousarray(image[:, :, :3]).tobytes()
    image_stream = zlib.compress(raw_pixels)

    def pdf_string(value):
        text = str(value).encode("cp1252", errors="replace").decode("cp1252")
        return "(" + text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"

    def stream_object(dictionary, stream):
        return (f"<< {dictionary} /Length {len(stream)} >>\nstream\n".encode("ascii")
                + stream + b"\nendstream")

    page_width, page_height = 841.89, 595.28
    margin = 42.0
    available_width, available_height = page_width - 2 * margin, page_height - 130
    scale = min(available_width / width, available_height / height)
    draw_width, draw_height = width * scale, height * scale
    draw_x, draw_y = (page_width - draw_width) / 2, 68.0
    first_page = (
        f"BT /F1 18 Tf {margin:g} {page_height - 42:g} Td "
        f"{pdf_string(metadata['fluid'] + ' — ' + metadata['diagram_label'])} Tj ET\n"
        f"BT /F1 8 Tf {margin:g} 35 Td "
        f"{pdf_string('Ergebnis: ' + metadata['result']['id'] + f' | PNG: {width} × {height} px')} Tj ET\n"
        f"q {draw_width:.4f} 0 0 {draw_height:.4f} {draw_x:.4f} {draw_y:.4f} cm /Im0 Do Q\n"
    ).encode("cp1252", errors="replace")

    json_text = json.dumps(metadata, indent=2, ensure_ascii=True, default=repr)
    lines = []
    for line in json_text.splitlines():
        lines.extend(textwrap.wrap(line, width=108, subsequent_indent="    ", break_long_words=True,
                                   break_on_hyphens=False) or [""])
    lines_per_page = 52
    text_pages = [lines[offset:offset + lines_per_page] for offset in range(0, len(lines), lines_per_page)]
    if not text_pages:
        text_pages = [["{}"]]
    page_contents = [first_page]
    for page_number, page_lines in enumerate(text_pages, start=1):
        commands = [
            f"BT /F1 13 Tf {margin:g} {page_height - 42:g} Td "
            f"{pdf_string(f'Berichtsdaten ({page_number})')} Tj ET"
        ]
        y = page_height - 68
        for line in page_lines:
            commands.append(f"BT /F2 7 Tf {margin:g} {y:g} Td {pdf_string(line)} Tj ET")
            y -= 9.5
        page_contents.append(("\n".join(commands) + "\n").encode("cp1252", errors="replace"))

    image_dictionary = (f"/Type /XObject /Subtype /Image /Width {width} /Height {height} "
                        "/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode")
    objects = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        4: b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
        5: stream_object(image_dictionary + (" /SMask 6 0 R" if components == 4 else ""), image_stream),
    }
    if components == 4:
        alpha_pixels = np.ascontiguousarray(image[:, :, 3]).tobytes()
        objects[6] = stream_object(
            f"/Type /XObject /Subtype /Image /Width {width} /Height {height} "
            "/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode",
            zlib.compress(alpha_pixels))
    page_ids = []
    first_page_id = 7 if components == 4 else 6
    for index, content in enumerate(page_contents):
        page_id, content_id = first_page_id + index * 2, first_page_id + index * 2 + 1
        page_ids.append(page_id)
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> /XObject << /Im0 5 0 R >> >> "
            f"/Contents {content_id} 0 R >>").encode("ascii")
        objects[content_id] = stream_object("", content)
    objects[2] = (f"<< /Type /Pages /Kids [{' '.join(f'{page_id} 0 R' for page_id in page_ids)}] "
                  f"/Count {len(page_ids)} >>").encode("ascii")

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0] * (max(objects) + 1)
    for object_id in sorted(objects):
        offsets[object_id] = len(output)
        output.extend(f"{object_id} 0 obj\n".encode("ascii"))
        output.extend(objects[object_id])
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii"))
    with open(path, "wb") as pdf_file:
        pdf_file.write(output)


def _reserve_path(path):
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)


def write_report_pair(image, metadata, base_path):
    """Write a verified PNG/PDF pair without overwriting existing reports."""
    image = np.asarray(image)
    if image.ndim != 3 or image.shape[2] not in (3, 4) or not image.shape[0] or not image.shape[1]:
        raise ValueError("Report image must be a non-empty RGB or RGBA array.")
    base = Path(base_path)
    if base.suffix.lower() in (".png", ".pdf"):
        base = base.with_suffix("")
    directory = base.parent
    if not directory.is_dir():
        raise FileNotFoundError(f"Report directory does not exist: {directory}")

    metadata = dict(metadata)
    metadata["image_dimensions_px"] = {"width": int(image.shape[1]), "height": int(image.shape[0])}
    temporary_paths = []
    reserved_paths = []
    try:
        png_handle, png_temp = tempfile.mkstemp(prefix=f".{base.name}-", suffix=".png", dir=directory)
        os.close(png_handle)
        temporary_paths.append(Path(png_temp))
        pdf_handle, pdf_temp = tempfile.mkstemp(prefix=f".{base.name}-", suffix=".pdf", dir=directory)
        os.close(pdf_handle)
        temporary_paths.append(Path(pdf_temp))

        Image.fromarray(image).save(png_temp, format="PNG")
        with Image.open(png_temp) as check:
            check.verify()
        _write_pdf(pdf_temp, image, metadata)
        with open(pdf_temp, "rb") as pdf_file:
            contents = pdf_file.read()
        if not contents.startswith(b"%PDF-") or b"%%EOF" not in contents[-1024:]:
            raise OSError("Generated PDF could not be validated.")

        for suffix in range(10000):
            stem = base.name if suffix == 0 else f"{base.name}_{suffix}"
            png_path, pdf_path = directory / f"{stem}.png", directory / f"{stem}.pdf"
            try:
                _reserve_path(png_path)
                reserved_paths.append(png_path)
                _reserve_path(pdf_path)
                reserved_paths.append(pdf_path)
            except FileExistsError:
                for reserved in reserved_paths:
                    reserved.unlink(missing_ok=True)
                reserved_paths.clear()
                continue
            break
        else:
            raise FileExistsError("Unable to find an unused report filename pair.")

        os.replace(png_temp, png_path)
        temporary_paths.remove(Path(png_temp))
        os.replace(pdf_temp, pdf_path)
        temporary_paths.remove(Path(pdf_temp))
        reserved_paths.clear()
        return png_path, pdf_path
    except Exception:
        for path in reserved_paths:
            path.unlink(missing_ok=True)
        raise
    finally:
        for path in temporary_paths:
            path.unlink(missing_ok=True)


