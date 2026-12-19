TEMPLATES = {
    "educational_cards": {
        "label": "Educational cards",
        "diagram": "cards",
    },
    "coding_demonstration": {
        "label": "Coding demonstration",
        "diagram": "code",
    },
    "terminal_demonstration": {
        "label": "Terminal demonstration",
        "diagram": "terminal",
    },
    "flowchart": {
        "label": "Flowchart",
        "diagram": "flowchart",
    },
    "architecture_diagram": {
        "label": "Architecture diagram",
        "diagram": "architecture",
    },
    "concept_animation": {
        "label": "Concept animation",
        "diagram": "concept",
    },
}


CATEGORY_VISUALS = {
    "Programming": "code",
    "Git/GitHub": "terminal",
    "Web development": "architecture",
    "Artificial intelligence": "neural",
    "Cybersecurity": "security",
    "Blockchain": "blocks",
    "Cloud computing": "cloud",
    "DevOps": "docker",
    "Databases": "database",
    "Networking": "network",
    "Computer science": "flowchart",
    "Software engineering": "cards",
}


def resolve_visual(category: str, template: str) -> str:
    if template in TEMPLATES and TEMPLATES[template]["diagram"] != "cards":
        mapped = TEMPLATES[template]["diagram"]
        if mapped == "concept":
            return CATEGORY_VISUALS.get(category, "cards")
        return mapped
    return CATEGORY_VISUALS.get(category, "cards")
