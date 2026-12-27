"""Derive corrected heading context from immutable block identity and original section boundaries."""


def heading_paths(machine, changes):
    result = {}
    active = []
    for block in machine.blocks:
        path = block.heading_path
        is_heading = (
            block.block_type == "heading" or block.source_refs[0].location.semantic_role == "title"
        )
        if is_heading and path and path[-1] == block.text:
            active = [item for item in active if len(item[0]) < len(path)]
            change = changes.get(block.block_id, {})
            label = None if change.get("irrelevant") else change.get("text", block.text)
            active.append((tuple(path), label))
        corrected = []
        for depth, label in enumerate(path, 1):
            prefix = tuple(path[:depth])
            value = next((value for key, value in reversed(active) if key == prefix), label)
            if value is not None:
                corrected.append(value)
        result[block.block_id] = corrected
    return result
