from pathlib import Path

from graphviz import Digraph
from workflows.graph import build_graph


OUTPUT = Path("results/diagrams")


def main():

    OUTPUT.mkdir(parents=True, exist_ok=True)

    graph = build_graph()
    structure = graph.get_graph()

    # Architecture Mermaid originale

    mermaid = structure.draw_mermaid()

    mermaid_path = OUTPUT / "eduforge_langgraph.mmd"

    mermaid_path.write_text(
        mermaid,
        encoding="utf-8"
    )

    # Architecture graphique personnalisee

    diagram = Digraph("EduForge_AI")

    diagram.attr(
        rankdir="TB",
        bgcolor="white",
        pad="0.4",
        nodesep="0.6",
        ranksep="0.65",
        dpi="200",
        label="EduForge AI — Architecture multi-agents LangGraph",
        labelloc="t",
        fontsize="22",
        fontname="Arial"
    )

    diagram.attr(
        "node",
        shape="box",
        style="rounded,filled",
        fontname="Arial",
        fontsize="12",
        color="#233348",
        fontcolor="#233348",
        penwidth="1.4",
        margin="0.18,0.12"
    )

    diagram.attr(
        "edge",
        fontname="Arial",
        fontsize="10",
        color="#64748B",
        fontcolor="#334155",
        arrowsize="0.8"
    )

    labels = {
        "__start__": "START",
        "load": "Chargement\nPDF / PPTX",
        "chunk": "Decoupage\nPassages du cours",
        "analyze": "Agent analyste\nNotions et objectifs",
        "select": "Selection pedagogique\nObjectif + source",
        "generate": "Agent generateur\nQwen 2.5",
        "evaluate": "Critique hybride\nQwen + Llama + Python",
        "correct": "Agent correcteur\nRegeneration guidee",
        "finalize": "Finalisation\nStatut et historique",
        "__end__": "END"
    }

    colors = {
        "__start__": "#233348",
        "__end__": "#233348",
        "load": "#FFF3E0",
        "chunk": "#FFF3E0",
        "analyze": "#FFD8AD",
        "select": "#FFF3E0",
        "generate": "#FFD8AD",
        "evaluate": "#FFB870",
        "correct": "#FFD8AD",
        "finalize": "#E2F0E5"
    }

    for name in structure.nodes:

        attributes = {
            "label": labels.get(name, name),
            "fillcolor": colors.get(
                name, "#FFFFFF"
            )
        }

        if name in ("__start__", "__end__"):

            attributes["shape"] = "oval"
            attributes["fontcolor"] = "white"

        diagram.node(name, **attributes)

    for edge in structure.edges:

        source = edge.source
        target = edge.target

        attributes = {}

        if edge.conditional:

            attributes["style"] = "dashed"

        if source == "evaluate" and target == "correct":

            attributes.update({
                "label": "Revision necessaire",
                "color": "#EA580C",
                "penwidth": "2"
            })

        elif source == "correct" and target == "evaluate":

            attributes.update({
                "label": "Reevaluation",
                "color": "#EA580C",
                "penwidth": "2",
                "constraint": "false"
            })

        elif source == "evaluate" and target == "finalize":

            attributes["label"] = "Acceptation / arret"

        elif source == "correct" and target == "finalize":

            attributes["label"] = "Echec / repetition / limite"

        elif target == "finalize":

            attributes.update({
                "label": "Erreur",
                "color": "#B91C1C",
                "fontcolor": "#B91C1C",
                "constraint": "false"
            })

        diagram.edge(
            source,
            target,
            **attributes
        )

    # Export PNG et SVG

    for extension in ("png", "svg"):

        diagram.render(
            filename="eduforge_langgraph",
            directory=str(OUTPUT),
            format=extension,
            cleanup=True
        )

    print("=" * 65)
    print("     EDUFORGE AI - VISUALISATION LANGGRAPH")
    print("=" * 65)

    print("Noeuds :", len(structure.nodes))
    print("Transitions :", len(structure.edges))

    print("\n--- FICHIERS GENERES ---")

    for extension in ("mmd", "png", "svg"):

        path = OUTPUT / (
            "eduforge_langgraph." + extension
        )

        assert path.is_file()
        assert path.stat().st_size > 0

        print(
            f"[OK] {path.name} : "
            f"{path.stat().st_size / 1024:.2f} Ko"
        )

    print("\n[OK] Architecture extraite du graphe reel")
    print("[OK] Reflection Loop visualisee")
    print("[OK] Transitions conditionnelles visualisees")
    print("[OK] Exports graphiques disponibles")

    print("=" * 65)


if __name__ == "__main__":
    main()
