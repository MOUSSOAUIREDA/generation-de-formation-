import html
import json
import math
import re
import textwrap
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.generative_ai.client import generate_text


IconName = Literal["gear", "database", "brain", "check", "alert", "layers", "target", "chart"]


class DiagramNode(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    id: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=2, max_length=45)
    detail: str = Field(default="", max_length=65)
    group: Literal["primary", "secondary", "accent", "left", "right"] = "primary"
    icon: IconName = "layers"


class DiagramEdge(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    from_id: str = Field(min_length=1, max_length=40)
    to_id: str = Field(min_length=1, max_length=40)
    label: str = Field(default="", max_length=28)


class VisualDiagramPlan(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    diagram_type: Literal["process", "hierarchy", "comparison", "concept_map"]
    title: str = Field(min_length=3, max_length=90)
    subtitle: str = Field(default="", max_length=110)
    explanation: str = Field(default="", max_length=420)
    left_header: str = Field(default="Approche / Constat", max_length=40)
    right_header: str = Field(default="Solution / Impact", max_length=40)
    nodes: list[DiagramNode] = Field(min_length=3, max_length=7)
    edges: list[DiagramEdge] = Field(default_factory=list)


_PALETTE = {
    "primary": {"fill": "#ffffff", "stroke": "#c4d7d5", "accent": "#1d4e4a", "soft": "#ecf3f2"},
    "accent": {"fill": "#f2f8f7", "stroke": "#1d4e4a", "accent": "#1d4e4a", "soft": "#d7eae7"},
    "secondary": {"fill": "#ffffff", "stroke": "#d2d2c8", "accent": "#475569", "soft": "#eef2f6"},
    "left": {"fill": "#ffffff", "stroke": "#b8d4d1", "accent": "#1d4e4a", "soft": "#ecf3f2"},
    "right": {"fill": "#ffffff", "stroke": "#dfc184", "accent": "#9a600c", "soft": "#fbf3e2"},
}


def _icon_svg(icon: str, cx: float, cy: float, color: str) -> str:
    """Dessine une icône vectorielle 16x16 centrée en (cx, cy)."""
    ox = cx - 8
    oy = cy - 8
    paths = {
        "database": (
            f'<ellipse cx="{cx}" cy="{oy+4}" rx="6" ry="2.2" fill="none" stroke="{color}" stroke-width="1.6"/>'
            f'<path d="M {cx-6} {oy+4} v 8 c 0 1.2 2.7 2.2 6 2.2 s 6-1 6-2.2 v -8" fill="none" stroke="{color}" stroke-width="1.6"/>'
            f'<path d="M {cx-6} {oy+8} c 0 1.2 2.7 2.2 6 2.2 s 6-1 6-2.2" fill="none" stroke="{color}" stroke-width="1.4"/>'
        ),
        "brain": (
            f'<circle cx="{cx}" cy="{cy}" r="6.2" fill="none" stroke="{color}" stroke-width="1.6"/>'
            f'<circle cx="{cx-2.2}" cy="{cy-1.5}" r="1.1" fill="{color}"/>'
            f'<circle cx="{cx+2.2}" cy="{cy-1.5}" r="1.1" fill="{color}"/>'
            f'<circle cx="{cx}" cy="{cy+2.5}" r="1.1" fill="{color}"/>'
            f'<path d="M {cx-2.2} {cy-1.5} L {cx+2.2} {cy-1.5} L {cx} {cy+2.5} Z" fill="none" stroke="{color}" stroke-width="1.1"/>'
        ),
        "check": (
            f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="none" stroke="{color}" stroke-width="1.6"/>'
            f'<path d="M {cx-3.2} {cy+0.2} l 2.2 2.3 l 4.4-4.6" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        ),
        "alert": (
            f'<path d="M {cx} {oy+2} L {ox+14.5} {oy+13.5} L {ox+1.5} {oy+13.5} Z" fill="none" stroke="{color}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<line x1="{cx}" y1="{oy+6.5}" x2="{cx}" y2="{oy+9.8}" stroke="{color}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<circle cx="{cx}" cy="{oy+11.8}" r="0.8" fill="{color}"/>'
        ),
        "gear": (
            f'<circle cx="{cx}" cy="{cy}" r="2.6" fill="none" stroke="{color}" stroke-width="1.6"/>'
            f'<circle cx="{cx}" cy="{cy}" r="6" fill="none" stroke="{color}" stroke-width="1.6" stroke-dasharray="2.5 2"/>'
        ),
        "target": (
            f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="none" stroke="{color}" stroke-width="1.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="3.4" fill="none" stroke="{color}" stroke-width="1.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="1.2" fill="{color}"/>'
        ),
        "chart": (
            f'<line x1="{ox+2}" y1="{oy+14}" x2="{ox+14}" y2="{oy+14}" stroke="{color}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<rect x="{ox+3}" y="{oy+8}" width="2.4" height="5.5" rx="0.6" fill="{color}"/>'
            f'<rect x="{ox+7}" y="{oy+5}" width="2.4" height="8.5" rx="0.6" fill="{color}"/>'
            f'<rect x="{ox+11}" y="{oy+2.5}" width="2.4" height="11" rx="0.6" fill="{color}"/>'
        ),
    }
    return paths.get(
        icon,
        (
            f'<polygon points="{cx},{oy+2} {ox+14.5},{oy+5.8} {cx},{oy+9.6} {ox+1.5},{oy+5.8}" fill="none" stroke="{color}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<path d="M {ox+2} {oy+9.5} L {cx} {oy+13} L {ox+14} {oy+9.5}" fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round"/>'
        ),
    )


_ALLOWED_ICONS = {"gear", "database", "brain", "check", "alert", "layers", "target", "chart"}
_ALLOWED_GROUPS = {"primary", "secondary", "accent", "left", "right"}
_ALLOWED_TYPES = {"process", "hierarchy", "comparison", "concept_map"}


def _clean_json(raw: str) -> str:
    cleaned = raw.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE)
    if match:
        cleaned = match.group(1).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return cleaned


def _normalize_raw_plan(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("Format JSON de schéma invalide.")

    dtype = str(data.get("diagram_type", "process")).strip().lower()
    data["diagram_type"] = dtype if dtype in _ALLOWED_TYPES else "process"
    data["title"] = str(data.get("title") or "Schéma pédagogique").strip()[:90]
    data["subtitle"] = str(data.get("subtitle") or "").strip()[:110]
    data["explanation"] = str(data.get("explanation") or "").strip()[:420]
    data["left_header"] = str(data.get("left_header") or "Approche / Constat").strip()[:40]
    data["right_header"] = str(data.get("right_header") or "Solution / Impact").strip()[:40]

    raw_nodes = data.get("nodes") or []
    norm_nodes = []
    for idx, node in enumerate(raw_nodes[:7], start=1):
        if not isinstance(node, dict):
            continue
        nid = str(node.get("id") or f"n{idx}").strip()[:40]
        label = str(node.get("label") or f"Étape {idx}").strip()[:45]
        if len(label) < 2:
            label = f"Bloc {idx}"
        detail = str(node.get("detail") or "").strip()[:65]
        group = str(node.get("group") or "primary").strip().lower()
        icon = str(node.get("icon") or "layers").strip().lower()
        norm_nodes.append({
            "id": nid,
            "label": label,
            "detail": detail,
            "group": group if group in _ALLOWED_GROUPS else "primary",
            "icon": icon if icon in _ALLOWED_ICONS else "layers",
        })
    data["nodes"] = norm_nodes

    raw_edges = data.get("edges") or []
    norm_edges = []
    for edge in raw_edges:
        if not isinstance(edge, dict):
            continue
        f_id = str(edge.get("from_id") or "").strip()[:40]
        t_id = str(edge.get("to_id") or "").strip()[:40]
        if f_id and t_id:
            norm_edges.append({
                "from_id": f_id,
                "to_id": t_id,
                "label": str(edge.get("label") or "").strip()[:28],
            })
    data["edges"] = norm_edges
    return data


def _sanitize_plan(plan: VisualDiagramPlan) -> VisualDiagramPlan:
    seen_ids: set[str] = set()
    unique_nodes: list[DiagramNode] = []
    for node in plan.nodes:
        if node.id not in seen_ids:
            seen_ids.add(node.id)
            unique_nodes.append(node)
    plan.nodes = unique_nodes
    plan.edges = [
        e for e in plan.edges
        if e.from_id in seen_ids and e.to_id in seen_ids and e.from_id != e.to_id
    ]
    return plan


def generate_visual_plan(
    lesson_title: str,
    lesson_content: str,
    rag_context: str | None = None,
) -> VisualDiagramPlan:
    """
    Étape 1 (LLM + RAG) : extrait un schéma visuel minimaliste et graphique
    (mots-clés courts, icônes sémantiques, relations claires).
    """
    if not lesson_content or not lesson_content.strip():
        raise ValueError("La leçon ne contient aucun contenu pour générer un schéma.")

    rag_block = ""
    if rag_context and rag_context.strip():
        rag_block = f"\nEXTRAITS RAG :\n{rag_context[:5000].strip()}\n"

    prompt = f"""
Tu es un designer d'infographies pédagogiques. Crée un schéma VISUEL, épuré et percutant en français (minimum de texte).

LEÇON : {lesson_title}
CONTENU :
{lesson_content[:6000].strip()}
{rag_block}

Choisis le `diagram_type` le PLUS adapté au sujet (ne mets pas toujours "process" !) :
- "process" : pipeline ou méthode étape par étape (4 à 6 nœuds).
- "hierarchy" : architecture ou taxonomie (1er nœud = racine en haut, 3 à 5 enfants dessous).
- "comparison" : problèmes vs solutions, avant vs après, ou 2 approches (`group: "left"` vs `group: "right"`, avec `left_header` et `right_header`).
- "concept_map" : carte radiale autour d'un thème central (1er nœud = centre, 4 à 5 nœuds autour avec `edges` nommés).

RÈGLES STRICTES (VISUEL + EXPLICATIF) :
- Retourne UNIQUEMENT un JSON valide (aucun texte autour, aucun Markdown).
- 4 à 6 nœuds maximum.
- `label` : titre clair et parlant (2 à 5 mots, <= 34 caractères).
- `detail` : explication courte et concrète du rôle de ce bloc (<= 55 caractères, pas de roman).
- `edges` : relie les blocs avec des verbes explicatifs courts (`"alimente"`, `"détecte"`, `"compense"`, `"produit"`, `"valide"`).
- `icon` : choisis pertinemment parmi `gear`, `database`, `brain`, `check`, `alert`, `layers`, `target`, `chart`.
- `explanation` : 2 à 3 phrases claires (<= 380 caractères) qui expliquent concrètement la logique du schéma et ce qu'il faut retenir.

EXEMPLE :
{{
  "diagram_type": "comparison",
  "title": "Défi des données rares vs Solutions",
  "subtitle": "Comment entraîner un modèle fiable avec peu de défauts",
  "explanation": "L'augmentation synthétique et la détection d'anomalies compensent efficacement la rareté des défauts réels.",
  "left_header": "Limites initiales",
  "right_header": "Solutions IA",
  "nodes": [
    {{"id": "n1", "label": "Peu de défauts", "detail": "Classes très déséquilibrées", "group": "left", "icon": "alert"}},
    {{"id": "n2", "label": "Sur-apprentissage", "detail": "Modèle biaisé vers le sain", "group": "left", "icon": "chart"}},
    {{"id": "n3", "label": "Synthèse GAN", "detail": "Générer des défauts réalistes", "group": "right", "icon": "layers"}},
    {{"id": "n4", "label": "Apprentissage normal", "detail": "Détecter toute déviation", "group": "right", "icon": "brain"}}
  ],
  "edges": []
}}
"""
    last_err: Exception | None = None
    for _ in range(2):
        response = generate_text(prompt)
        try:
            data = json.loads(_clean_json(response))
            data = _normalize_raw_plan(data)
            plan = VisualDiagramPlan.model_validate(data)
            return _sanitize_plan(plan)
        except Exception as exc:
            last_err = exc
            continue
    raise ValueError(f"Schéma JSON invalide retourné par Gemini : {last_err}") from last_err


def _wrap(text: str, width: int, max_lines: int) -> list[str]:
    lines = textwrap.wrap(text.strip(), width=width) if text else []
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        if len(lines[-1]) > 3:
            lines[-1] = lines[-1][:-1].rstrip() + "…"
    return lines


def _card_metrics(node: DiagramNode, w: float) -> tuple[list[str], list[str], float]:
    title_lines = _wrap(node.label, width=max(14, int((w - 68) / 7.8)), max_lines=2)
    detail_lines = _wrap(node.detail, width=max(16, int((w - 68) / 6.5)), max_lines=2)
    needed_h = 26 + len(title_lines) * 16 + (len(detail_lines) * 14 + 6 if detail_lines else 0) + 16
    return title_lines, detail_lines, max(82.0, float(needed_h))


def _render_visual_card(
    x: float,
    y: float,
    w: float,
    h: float,
    node: DiagramNode,
    step_num: int | None = None,
) -> str:
    style = _PALETTE.get(node.group, _PALETTE["primary"])
    if node.icon == "alert" and node.group in ("primary", "left"):
        accent_color = "#b45309"
        soft_color = "#fef3c7"
    else:
        accent_color = style["accent"]
        soft_color = style["soft"]

    title_lines, detail_lines, _ = _card_metrics(node, w)

    parts = [
        "<g>",
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="12" '
        f'fill="{style["fill"]}" stroke="{style["stroke"]}" stroke-width="1.5" filter="url(#cardShadow)"/>',
        f'<rect x="{x:.1f}" y="{y + 10:.1f}" width="4.5" height="{h - 20:.1f}" rx="2.2" fill="{accent_color}"/>',
        f'<circle cx="{x + 30:.1f}" cy="{y + h / 2:.1f}" r="18" fill="{soft_color}"/>',
        _icon_svg(node.icon, x + 30, y + h / 2, accent_color),
    ]

    if step_num is not None:
        parts.append(
            f'<circle cx="{x + w - 16:.1f}" cy="{y + 16:.1f}" r="10.5" fill="{accent_color}"/>'
            f'<text x="{x + w - 16:.1f}" y="{y + 19.5:.1f}" text-anchor="middle" '
            f'font-size="10" font-weight="700" fill="#ffffff">{step_num}</text>'
        )

    content_h = len(title_lines) * 16 + (len(detail_lines) * 14 + 4 if detail_lines else 0)
    ty = y + (h - content_h) / 2 + 13
    tx = x + 58

    for idx, line in enumerate(title_lines):
        parts.append(
            f'<text x="{tx:.1f}" y="{ty + idx * 16:.1f}" '
            f'font-size="13.5" font-weight="700" fill="#191918">{html.escape(line)}</text>'
        )

    dy_start = ty + len(title_lines) * 16 + 3
    for idx, line in enumerate(detail_lines):
        parts.append(
            f'<text x="{tx:.1f}" y="{dy_start + idx * 14:.1f}" '
            f'font-size="11" font-weight="500" fill="#6f6f68">{html.escape(line)}</text>'
        )

    parts.append("</g>")
    return "\n".join(parts)


def _render_connector(
    path_d: str,
    mx: float,
    my: float,
    label: str = "",
) -> str:
    svg = [
        f'<path d="{path_d}" fill="none" stroke="#1d4e4a" stroke-width="2" '
        f'marker-end="url(#arrow)" opacity="0.82"/>'
    ]
    if label:
        safe = html.escape(label[:22])
        pw = max(44, len(safe) * 6.4 + 14)
        svg.append(
            f'<rect x="{mx - pw / 2:.1f}" y="{my - 10:.1f}" width="{pw:.1f}" height="20" '
            f'rx="10" fill="#ffffff" stroke="#c4d7d5" stroke-width="1.2"/>'
            f'<text x="{mx:.1f}" y="{my + 3.5:.1f}" text-anchor="middle" '
            f'font-size="10" font-weight="600" fill="#1d4e4a">{safe}</text>'
        )
    return "\n".join(svg)


def _rect_edge_point(cx: float, cy: float, w: float, h: float, tx: float, ty: float) -> tuple[float, float]:
    """Point d'intersection entre le segment (cx,cy)->(tx,ty) et le bord du rectangle."""
    dx = tx - cx
    dy = ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    scale_x = (w / 2) / abs(dx) if dx != 0 else float("inf")
    scale_y = (h / 2) / abs(dy) if dy != 0 else float("inf")
    t = min(scale_x, scale_y)
    return cx + dx * t, cy + dy * t


def render_diagram_svg(plan: VisualDiagramPlan) -> str:
    """
    Étape 2 (Moteur graphique SVG) : produit un schéma visuel épuré avec icônes,
    connecteurs géométriques sans chevauchement et texte minimaliste.
    """
    width = 1000
    header_h = 74
    nodes = plan.nodes
    n = len(nodes)
    elements: list[str] = []

    if plan.diagram_type == "process":
        cols = min(3, n)
        rows = (n + cols - 1) // cols
        card_w = 268
        card_h = max(_card_metrics(nd, card_w)[2] for nd in nodes)
        gap_x, gap_y = 56, 52
        total_w = cols * card_w + (cols - 1) * gap_x
        start_x = (width - total_w) / 2
        start_y = header_h + 24

        positions = {}
        for idx, node in enumerate(nodes):
            r, c = divmod(idx, cols)
            x = start_x + c * (card_w + gap_x)
            y = start_y + r * (card_h + gap_y)
            positions[node.id] = (x, y, card_w, card_h)

        edge_labels = {(e.from_id, e.to_id): e.label for e in plan.edges}
        for idx in range(n - 1):
            a, b = nodes[idx], nodes[idx + 1]
            x1, y1, w1, h1 = positions[a.id]
            x2, y2, w2, h2 = positions[b.id]
            lbl = edge_labels.get((a.id, b.id), "")
            if idx // cols == (idx + 1) // cols:
                sx, sy = x1 + w1, y1 + h1 / 2
                ex, ey = x2, y2 + h2 / 2
                elements.append(_render_connector(f"M {sx:.1f} {sy:.1f} L {ex:.1f} {ey:.1f}", (sx + ex) / 2, sy, lbl))
            else:
                # Clean orthogonal elbow from bottom of row-end to top of next-row-start
                sx, sy = x1 + w1 / 2, y1 + h1
                ex, ey = x2 + w2 / 2, y2
                mid_y = (sy + ey) / 2
                path_d = f"M {sx:.1f} {sy:.1f} L {sx:.1f} {mid_y:.1f} L {ex:.1f} {mid_y:.1f} L {ex:.1f} {ey:.1f}"
                elements.append(_render_connector(path_d, (sx + ex) / 2, mid_y, lbl))

        for idx, node in enumerate(nodes):
            x, y, w, h = positions[node.id]
            elements.append(_render_visual_card(x, y, w, h, node, step_num=idx + 1))

        height = int(start_y + rows * card_h + (rows - 1) * gap_y + 32)

    elif plan.diagram_type == "hierarchy":
        root = nodes[0]
        children = nodes[1:]
        root_w = 340
        root_h = _card_metrics(root, root_w)[2]
        root_x = (width - root_w) / 2
        root_y = header_h + 20

        cols = min(3, max(1, len(children)))
        rows = (len(children) + cols - 1) // cols
        card_w = 276
        card_h = max((_card_metrics(ch, card_w)[2] for ch in children), default=84.0)
        gap_x, gap_y = 36, 36
        start_y = root_y + root_h + 56
        bus_y = root_y + root_h + 28

        elements.append(
            f'<line x1="{width / 2:.1f}" y1="{root_y + root_h:.1f}" '
            f'x2="{width / 2:.1f}" y2="{bus_y:.1f}" stroke="#1d4e4a" stroke-width="2"/>'
            f'<circle cx="{width / 2:.1f}" cy="{bus_y:.1f}" r="3.5" fill="#1d4e4a"/>'
        )

        child_positions = []
        top_row_xs = []
        for idx, child in enumerate(children):
            r, c = divmod(idx, cols)
            row_count = min(cols, len(children) - r * cols)
            row_w = row_count * card_w + (row_count - 1) * gap_x
            row_start_x = (width - row_w) / 2
            x = row_start_x + c * (card_w + gap_x)
            y = start_y + r * (card_h + gap_y)
            child_positions.append((child, x, y))
            if r == 0:
                cx = x + card_w / 2
                top_row_xs.append(cx)
                elements.append(
                    f'<line x1="{cx:.1f}" y1="{bus_y:.1f}" x2="{cx:.1f}" y2="{y:.1f}" '
                    f'stroke="#1d4e4a" stroke-width="2" marker-end="url(#arrow)"/>'
                )

        if top_row_xs:
            elements.append(
                f'<line x1="{min(top_row_xs):.1f}" y1="{bus_y:.1f}" '
                f'x2="{max(top_row_xs):.1f}" y2="{bus_y:.1f}" stroke="#1d4e4a" stroke-width="2"/>'
            )

        elements.append(_render_visual_card(root_x, root_y, root_w, root_h, root))
        for child, x, y in child_positions:
            elements.append(_render_visual_card(x, y, card_w, card_h, child))

        height = int(start_y + rows * card_h + (rows - 1) * gap_y + 32)

    elif plan.diagram_type == "comparison":
        left_nodes = [nd for nd in nodes if nd.group == "left"]
        right_nodes = [nd for nd in nodes if nd.group == "right"]
        if not left_nodes or not right_nodes:
            mid = max(1, n // 2)
            left_nodes, right_nodes = nodes[:mid], nodes[mid:]

        col_w, gap_y = 400, 18
        card_h = max(_card_metrics(nd, col_w)[2] for nd in nodes)
        left_x, right_x = 55, 545
        banner_y = header_h + 18
        start_y = banner_y + 42

        elements.append(
            f'<rect x="{left_x}" y="{banner_y}" width="{col_w}" height="30" rx="8" fill="#1d4e4a"/>'
            f'<text x="{left_x + col_w / 2:.1f}" y="{banner_y + 19.5}" text-anchor="middle" '
            f'font-size="12" font-weight="700" fill="#ffffff">{html.escape(plan.left_header)}</text>'
            f'<rect x="{right_x}" y="{banner_y}" width="{col_w}" height="30" rx="8" fill="#9a600c"/>'
            f'<text x="{right_x + col_w / 2:.1f}" y="{banner_y + 19.5}" text-anchor="middle" '
            f'font-size="12" font-weight="700" fill="#ffffff">{html.escape(plan.right_header)}</text>'
        )

        for idx, node in enumerate(left_nodes):
            node.group = "left"
            elements.append(_render_visual_card(left_x, start_y + idx * (card_h + gap_y), col_w, card_h, node))
        for idx, node in enumerate(right_nodes):
            node.group = "right"
            elements.append(_render_visual_card(right_x, start_y + idx * (card_h + gap_y), col_w, card_h, node))

        max_rows = max(len(left_nodes), len(right_nodes), 1)
        div_h = max_rows * card_h + (max_rows - 1) * gap_y
        mid_y = start_y + div_h / 2
        elements.append(
            f'<line x1="500" y1="{banner_y:.1f}" x2="500" y2="{start_y + div_h:.1f}" '
            f'stroke="#d5d5cb" stroke-width="2" stroke-dasharray="5 5"/>'
            f'<circle cx="500" cy="{mid_y:.1f}" r="18" fill="#191918"/>'
            f'<text x="500" y="{mid_y + 4:.1f}" text-anchor="middle" '
            f'font-size="11" font-weight="700" fill="#ffffff">VS</text>'
        )
        height = int(start_y + div_h + 32)

    else:  # concept_map — radial hub-and-spoke
        center = nodes[0]
        outer = nodes[1:]
        cx, cy = width / 2, header_h + 215
        hub_w = 246
        hub_h = _card_metrics(center, hub_w)[2]
        card_w = 232
        card_h = max((_card_metrics(nd, card_w)[2] for nd in outer), default=82.0)
        rx, ry = 345, 160

        outer_coords = []
        for idx, node in enumerate(outer):
            angle = -math.pi / 2 + (2 * math.pi * idx) / max(len(outer), 1)
            nx = cx + rx * math.cos(angle) - card_w / 2
            ny = cy + ry * math.sin(angle) - card_h / 2
            outer_coords.append((node, nx, ny))

        edge_labels = {(e.from_id, e.to_id): e.label for e in plan.edges}
        for node, nx, ny in outer_coords:
            ocx, ocy = nx + card_w / 2, ny + card_h / 2
            sx, sy = _rect_edge_point(cx, cy, hub_w, hub_h, ocx, ocy)
            ex, ey = _rect_edge_point(ocx, ocy, card_w, card_h, cx, cy)
            lbl = edge_labels.get((center.id, node.id)) or edge_labels.get((node.id, center.id), "")
            elements.append(
                _render_connector(f"M {sx:.1f} {sy:.1f} L {ex:.1f} {ey:.1f}", (sx + ex) / 2, (sy + ey) / 2, lbl)
            )

        elements.append(_render_visual_card(cx - hub_w / 2, cy - hub_h / 2, hub_w, hub_h, center))
        for node, nx, ny in outer_coords:
            elements.append(_render_visual_card(nx, ny, card_w, card_h, node))

        height = int(cy + ry + card_h / 2 + 32)

    title_safe = html.escape(plan.title)
    subtitle_safe = html.escape(plan.subtitle)
    explanation_safe = html.escape(plan.explanation or "")
    type_badge = {
        "process": "PROCESSUS",
        "hierarchy": "ARCHITECTURE",
        "comparison": "COMPARATIF",
        "concept_map": "CARTE VISUELLE",
    }.get(plan.diagram_type, "SCHÉMA")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" style="font-family: 'IBM Plex Sans', 'Segoe UI', sans-serif; background: #f6f6f3; border-radius: 12px;">
  <desc id="pedagogical-explanation">{explanation_safe}</desc>
  <defs>
    <pattern id="dotGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="#deded4"/>
    </pattern>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4e4a"/>
    </marker>
    <filter id="cardShadow" x="-4%" y="-4%" width="108%" height="112%">
      <feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#191918" flood-opacity="0.06"/>
    </filter>
  </defs>
  <rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="#f6f6f3"/>
  <rect x="0" y="{header_h}" width="{width}" height="{height - header_h}" fill="url(#dotGrid)" opacity="0.65"/>
  <rect x="24" y="16" width="124" height="22" rx="6" fill="#ecf3f2" stroke="#c4d7d5"/>
  <text x="86" y="30.5" text-anchor="middle" font-size="10" font-weight="700" fill="#1d4e4a" letter-spacing="0.6">{type_badge}</text>
  <text x="160" y="32" font-size="16.5" font-weight="700" fill="#191918">{title_safe}</text>
  <text x="24" y="54" font-size="12" fill="#6f6f68">{subtitle_safe}</text>
  <line x1="24" y1="{header_h - 4}" x2="{width - 24}" y2="{header_h - 4}" stroke="#e2e2da" stroke-width="1"/>
  {"".join(elements)}
</svg>"""


def generate_lesson_visual_svg(
    lesson_title: str,
    lesson_content: str,
    rag_context: str | None = None,
) -> str:
    plan = generate_visual_plan(
        lesson_title=lesson_title,
        lesson_content=lesson_content,
        rag_context=rag_context,
    )
    return render_diagram_svg(plan)
