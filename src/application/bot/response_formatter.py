from decimal import Decimal
from src.domain.expense.entities import Expense
from src.domain.loan.entities import Loan, LoanDirection, LoanStatus

WELCOME_TEXT = """👋 ¡Hola! Soy tu *asistente de gastos y préstamos* 🤖

Con solo escribirme en lenguaje natural puedo ayudarte a:
💰 Registrar y organizar tus gastos por categoría
💸 Llevar el control de préstamos que das o recibes

Por ejemplo puedes escribirme:
• _"gaste 10 soles en almuerzo"_
• _"le presté 50 soles a Juan"_
• _"¿cuánto gasté esta semana?"_

Escribe *ayuda* en cualquier momento para ver todos los comandos. ¡Empecemos! 🚀"""

HELP_TEXT = """🤖 *Bot de Gastos y Préstamos*

💰 *Gastos:*
• `gaste 50 en almuerzo`
• `gastos` / `gastos de hoy` / `gastos de esta semana`
• `gastos de comida` / `gastos de transporte hoy`
• `resumen` — total por categoría
• `borra mi último gasto`

💸 *Préstamos:*
• `le presté 100 a Juan`
• `Juan me prestó 50`
• `prestamos` — ver todos
• `Juan me pagó` / `le pagué a Juan`
• `borra el préstamo de Juan`

📊 *Presupuestos:*
• `mi presupuesto para comida es 300`
• `presupuestos` — ver mis límites

❓ Escribe *ayuda* para ver este menú"""


def format_expense_registered(expense: Expense) -> str:
    desc = f"\n📝 {expense.description}" if expense.description else ""
    return f"✅ Gasto registrado\n💰 S/{expense.amount:.2f} en *{expense.category.capitalize()}*{desc}"


_PERIOD_LABELS = {"today": "hoy", "week": "esta semana", "month": "este mes"}


def format_expenses_list(expenses: list[Expense], category: str | None = None, period: str | None = None) -> str:
    cat_title = f" en *{category.capitalize()}*" if category else ""
    period_title = f" de *{_PERIOD_LABELS.get(period, '')}*" if period else ""

    if not expenses:
        return f"📭 No tienes gastos registrados{cat_title}{period_title}."

    lines = [f"📋 *Tus gastos{cat_title}{period_title}:*\n"]
    total = Decimal("0")
    for i, e in enumerate(expenses, 1):
        desc = f" — {e.description}" if e.description else ""
        lines.append(f"{i}. S/{e.amount:.2f} | {e.category.capitalize()}{desc}")
        total += e.amount
    lines.append(f"\n💵 *Total: S/{total:.2f}*")
    return "\n".join(lines)


def format_summary(totals: dict[str, Decimal]) -> str:
    if not totals:
        return "📭 No tienes gastos registrados."
    lines = ["📊 *Resumen por categoría:*\n"]
    grand_total = Decimal("0")
    for category, total in sorted(totals.items()):
        lines.append(f"• {category.capitalize()}: S/{total:.2f}")
        grand_total += total
    lines.append(f"\n💵 *Total general: S/{grand_total:.2f}*")
    return "\n".join(lines)


def format_loan_registered(loan: Loan) -> str:
    desc = f"\n📝 {loan.description}" if loan.description else ""
    if loan.direction == LoanDirection.LENT:
        return f"✅ Préstamo registrado\n💸 Le prestaste S/{loan.amount:.2f} a *{loan.counterpart.capitalize()}*{desc}"
    return f"✅ Préstamo registrado\n💰 *{loan.counterpart.capitalize()}* te prestó S/{loan.amount:.2f}{desc}"


def format_loans_list(loans: list[Loan]) -> str:
    if not loans:
        return "📭 No tienes préstamos registrados."

    lent = [l for l in loans if l.direction == LoanDirection.LENT]
    borrowed = [l for l in loans if l.direction == LoanDirection.BORROWED]
    lines = ["📋 *Tus préstamos:*\n"]

    def render_group(items: list[Loan], prep: str) -> list[str]:
        pending = [l for l in items if l.status == LoanStatus.PENDING]
        paid = [l for l in items if l.status == LoanStatus.PAID]
        group = []
        for l in pending:
            desc = f" — {l.description}" if l.description else ""
            group.append(f"⏳ S/{l.amount:.2f} {prep} *{l.counterpart.capitalize()}*{desc}")
        for l in paid:
            desc = f" — {l.description}" if l.description else ""
            group.append(f"✅ S/{l.amount:.2f} {prep} {l.counterpart.capitalize()}{desc} _(pagado)_")
        if pending:
            total = sum(l.amount for l in pending)
            group.append(f"_Total pendiente: S/{total:.2f}_")
        return group

    if lent:
        lines.append("💸 *Lo que prestaste:*")
        lines.extend(render_group(lent, "a"))

    if borrowed:
        if lent:
            lines.append("")
        lines.append("💰 *Lo que te prestaron:*")
        lines.extend(render_group(borrowed, "de"))

    lent_pending = sum(l.amount for l in lent if l.status == LoanStatus.PENDING)
    borrowed_pending = sum(l.amount for l in borrowed if l.status == LoanStatus.PENDING)
    if lent_pending or borrowed_pending:
        balance = lent_pending - borrowed_pending
        lines.append("")
        if balance > 0:
            lines.append(f"📊 *Balance: te deben S/{balance:.2f}*")
        elif balance < 0:
            lines.append(f"📊 *Balance: debes S/{abs(balance):.2f}*")
        else:
            lines.append("📊 *Balance: estás a mano*")

    return "\n".join(lines)


def format_loan_paid(counterpart: str, count: int) -> str:
    if count == 0:
        return f"⚠️ No encontré préstamos pendientes con *{counterpart.capitalize()}*."
    return f"✅ Marcado como pagado: {count} préstamo(s) con *{counterpart.capitalize()}*."


def format_loan_deleted(counterpart: str, count: int) -> str:
    if count == 0:
        return f"⚠️ No encontré préstamos con *{counterpart.capitalize()}* para eliminar."
    return f"🗑️ Eliminado(s): {count} préstamo(s) con *{counterpart.capitalize()}*."


def format_expense_deleted(expense) -> str:
    if expense is None:
        return "📭 No tienes gastos registrados para borrar."
    desc = f" — {expense.description}" if expense.description else ""
    return f"🗑️ Último gasto eliminado\nS/{expense.amount:.2f} en *{expense.category.capitalize()}*{desc}"


def format_social(kind: str) -> str:
    responses = {
        "greeting": "Hola! 👋 ¿En qué te ayudo?",
        "thanks": "Con gusto! 😊 Si necesitas algo más, aquí estoy.",
        "goodbye": "Hasta luego! 👋 Cuídate.",
        "acknowledge": "Perfecto. Si necesitas algo más, escríbeme.",
    }
    return responses.get(kind, "😊")


def format_invite_request() -> str:
    return (
        "🔐 Hola! Este es un servicio *privado*.\n\n"
        "Ingresa tu *código de invitación* para continuar:"
    )


def format_invite_error() -> str:
    return "❌ Código inválido o ya utilizado.\nSolicita uno nuevo al administrador."


def format_invite_generated(code: str) -> str:
    return (
        f"✅ *Código de invitación generado:*\n\n"
        f"`{code}`\n\n"
        f"Compártelo con el usuario. Solo puede usarse *una vez*."
    )


def format_invites_list(codes: list) -> str:
    if not codes:
        return "📭 No has generado ningún código aún."
    lines = ["📋 *Códigos de invitación:*\n"]
    for c in codes:
        if c.used_at:
            used_by = c.used_by_chat_id or "?"
            lines.append(f"✅ `{c.code}` — usado por {used_by}")
        else:
            lines.append(f"⏳ `{c.code}` — disponible")
    return "\n".join(lines)


def format_pin_request() -> str:
    return format_invite_request()


def format_pin_error() -> str:
    return format_invite_error()


def format_welcome() -> str:
    return WELCOME_TEXT


def format_help() -> str:
    return HELP_TEXT


def format_large_amount_confirmation(amount, category: str) -> str:
    return (
        f"⚠️ Estás registrando *S/{amount:.2f}* en *{category.capitalize()}*.\n"
        f"¿Confirmas? Responde *sí* o *no*"
    )


def format_budget_set(category: str, amount) -> str:
    return f"✅ Presupuesto de *{category.capitalize()}* fijado en S/{amount:.2f} mensuales."


def format_budgets_list(budgets: dict, spent: dict) -> str:
    if not budgets:
        return "📭 No tienes presupuestos configurados."
    lines = ["📊 *Tus presupuestos:*\n"]
    for category, limit in sorted(budgets.items()):
        gastado = spent.get(category, Decimal("0"))
        pct = int(gastado / limit * 100) if limit else 0
        bar = "🟥" if pct >= 100 else "🟨" if pct >= 80 else "🟩"
        lines.append(f"{bar} *{category.capitalize()}:* S/{gastado:.2f} / S/{limit:.2f} ({pct}%)")
    return "\n".join(lines)


def format_service_error() -> str:
    return "⚙️ Servicio temporalmente no disponible. Intenta en unos segundos."


def format_unknown() -> str:
    return "❓ No entendí ese mensaje. Escribe *ayuda* para ver los comandos disponibles."


def format_blocked() -> str:
    return "🚫 Mensaje no permitido."
