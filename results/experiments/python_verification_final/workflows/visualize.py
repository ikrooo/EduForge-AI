from pathlib import Path

from graphviz import Digraph

from workflows.graph import build_graph


def export_graph():

    output = Path("results/diagrams")
    output.mkdir(parents=True, exist_ok=True)

    structure = build_graph().get_graph()

    labels = {
        "__start__": "START",
        "load": "Chargement du cours\nPDF / PPTX",
        "chunk": "Decoupage documentaire",
        "analyze": "Agent Analyste\nNotions et objectifs Bloom",
        "select": "Selection de l'objectif",
        "generate": "Agent Generateur\nQCM / Exercices / Fiches",
        "evaluate": "Critique hybride\nEvaluation pedagogique",
        "verify": "Verification scientifique\nAST + Sandbox Python",
        "correct": "Agent Correcteur\nFeedback critique et scientifique",
        "finalize": "Finalisation\nValidation humaine obligatoire",
        "__end__": "END"
    }

    dot = Digraph("EduForge_AI")

    dot.attr(
        rankdir="TB",
        bgcolor="#FFFFFF",
        pad="0.35",
        nodesep="0.55",
        ranksep="0.60",
        labelloc="t",
        label="EDUFORGE AI\nArchitecture agentique et verification scientifique",
        fontname="DejaVu Sans",
        fontsize="20",
        fontcolor="#172033"
    )

    dot.attr(
        "node",
        shape="box",
        style="rounded,filled",
        fontname="DejaVu Sans",
        fontsize="11",
        margin="0.25,0.16",
        color="#EA580C",
        fillcolor="#FFF7ED",
        fontcolor="#172033",
        penwidth="1.5"
    )

    dot.attr(
        "edge",
        fontname="DejaVu Sans",
        fontsize="9",
        color="#64748B",
        arrowsize="0.7"
    )

    for node_id in structure.nodes:

        attributes = {}

        if node_id in ("__start__", "__end__"):

            attributes = {
                "shape": "oval",
                "fillcolor": "#172033",
                "fontcolor": "#FFFFFF",
                "color": "#172033"
            }

        elif node_id == "verify":

            attributes = {
                "fillcolor": "#C2410C",
                "fontcolor": "#FFFFFF",
                "color": "#9A3412",
                "penwidth": "2.5"
            }

        elif node_id == "correct":

            attributes = {
                "fillcolor": "#FED7AA",
                "color": "#EA580C"
            }

        elif node_id == "finalize":

            attributes = {
                "fillcolor": "#E2E8F0",
                "color": "#172033"
            }

        dot.node(
            node_id,
            labels.get(node_id, node_id),
            **attributes
        )

    for edge in structure.edges:

        source = edge.source
        target = edge.target

        attributes = {}

        if source == "verify" and target == "correct":

            attributes = {
                "label": "Revision necessaire",
                "color": "#C2410C",
                "penwidth": "2"
            }

        elif source == "correct" and target == "evaluate":

            attributes = {
                "label": "Nouvelle evaluation",
                "color": "#EA580C",
                "penwidth": "2",
                "constraint": "false"
            }

        elif source == "verify" and target == "finalize":

            attributes = {
                "label": "Decision combinee / Arret",
                "color": "#15803D",
                "penwidth": "2"
            }

        elif source == "evaluate" and target == "verify":

            attributes = {
                "color": "#EA580C",
                "penwidth": "2"
            }

        elif target == "finalize":

            attributes = {
                "style": "dashed",
                "color": "#94A3B8",
                "constraint": "false"
            }

        dot.edge(source, target, **attributes)

    base = output / "eduforge_langgraph_scientific"

    for fmt in ("png", "svg"):

        dot.render(
            filename=str(base),
            format=fmt,
            cleanup=True
        )

    base.with_suffix(".mmd").write_text(
        structure.draw_mermaid(),
        encoding="utf-8"
    )

    print("=" * 65)
    print("    EDUFORGE AI - DIAGRAMME SCIENTIFIQUE")
    print("=" * 65)

    print("Noeuds fonctionnels :", len(structure.nodes) - 2)
    print("Noeuds totaux :", len(structure.nodes))
    print("Transitions :", len(structure.edges))

    assert len(structure.nodes) == 11
    assert len(structure.edges) == 18

    print("\n--- FICHIERS GENERES ---")

    for extension in ("png", "svg", "mmd"):

        file = base.with_suffix("." + extension)

        assert file.exists()
        assert file.stat().st_size > 0

        print(
            "[OK]",
            file,
            "|",
            file.stat().st_size,
            "octets"
        )

    print("\n[OK] Diagramme scientifique genere")
    print("[OK] Architecture issue du graphe compile")
    print("[OK] Reflection Loop representee")
    print("=" * 65)


if __name__ == "__main__":
    export_graph()
