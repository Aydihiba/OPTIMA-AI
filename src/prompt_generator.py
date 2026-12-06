from src.task_analyzer import Plan, Request


def generate(request: Request, plan: Plan) -> str:
    context = request.description.strip()
    if request.sensitive:
        context = "[Add authorized, minimized context inside an approved environment.]"
    elif not context:
        context = "[Insert the relevant facts and source excerpts.]"
    parts = [
        "Role: You are an administrative workflow assistant.",
        f"Objective: {request.task}.",
        f"Context: {context}",
        f"Input: {request.content}.",
        f"Required operations: {plan.rule.operations}",
        f"Output: {request.output}. Provide the result in a structure suitable for this format.",
        "Quality: Use the supplied evidence. Do not invent facts, numbers or sources. Flag missing information. Keep the result concise and verify important details against the source.",
    ]
    if request.sensitive:
        parts.append("Privacy: Work in an approved environment. Share only the minimum authorized information.")
    return "\n\n".join(parts)

