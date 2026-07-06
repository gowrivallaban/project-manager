"""matplotlib PNG charts (Agg backend) → base64 data URIs for the PDF."""

from __future__ import annotations

import base64
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from app.core.config import get_config  # noqa: E402


def _to_data_uri(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def completion_bar(items: list[dict]) -> str | None:
    if not items:
        return None
    labels = [i["title"][:24] for i in items]
    values = [i["percent"] for i in items]
    fig, ax = plt.subplots(figsize=(6, max(1.5, 0.4 * len(items))))
    ax.barh(labels, values, color="#1668dc")
    ax.set_xlim(0, 100)
    ax.set_xlabel("% complete")
    ax.invert_yaxis()
    for i, v in enumerate(values):
        ax.text(min(v + 2, 96), i, f"{v}%", va="center", fontsize=8)
    return _to_data_uri(fig)


def rag_trend(trend: list[dict]) -> str | None:
    if len(trend) < 1:
        return None
    cfg = get_config()
    order = {s.value: idx for idx, s in enumerate(cfg.rag_statuses)}  # worst=0
    colors = {s.value: s.color for s in cfg.rag_statuses}
    ys = [order.get(t["status"], len(order)) for t in trend]
    xs = list(range(len(trend)))
    fig, ax = plt.subplots(figsize=(6, 2.2))
    ax.step(xs, ys, where="post", color="#555")
    for x, t in zip(xs, trend):
        ax.plot(x, order.get(t["status"], len(order)), "o", color=colors.get(t["status"], "#555"))
    ax.set_yticks(list(order.values()))
    ax.set_yticklabels([s.label for s in cfg.rag_statuses], fontsize=8)
    ax.set_xticks(xs)
    ax.set_xticklabels([t["changed_at"][:10] for t in trend], rotation=45, ha="right", fontsize=7)
    ax.set_title("RAG trend")
    return _to_data_uri(fig)


def risk_pie(by_status: dict[str, int]) -> str | None:
    if not by_status:
        return None
    fig, ax = plt.subplots(figsize=(3.5, 3.5))
    ax.pie(
        list(by_status.values()),
        labels=list(by_status.keys()),
        autopct="%1.0f%%",
        colors=["#e5484d", "#f5a623", "#1668dc", "#30a46c", "#8c8c8c"],
        textprops={"fontsize": 8},
    )
    ax.set_title("Risks by status")
    return _to_data_uri(fig)
