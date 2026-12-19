"""Professional Calculator — A clean, single-file Flask web app ready for Render."""

import math
import os
from flask import Flask, redirect, render_template_string, request, session, url_for

app = Flask(__name__)

# Set a SECRET_KEY environment variable in Render for multi-worker deployments.
# If none is set, a random key is generated so the app still starts safely.
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24).hex()

MAX_HISTORY_ITEMS = 20

OPERATIONS = {
    "add": {"symbol": "+", "label": "Add", "needs_second": True},
    "subtract": {"symbol": "−", "label": "Subtract", "needs_second": True},
    "multiply": {"symbol": "×", "label": "Multiply", "needs_second": True},
    "divide": {"symbol": "÷", "label": "Divide", "needs_second": True},
    "percent": {"symbol": "%", "label": "Percent", "needs_second": False},
    "sqrt": {"symbol": "√", "label": "Sqrt", "needs_second": False},
    "power": {"symbol": "^", "label": "Power", "needs_second": True},
}


def format_number(value: float) -> str:
    """Format a float cleanly without trailing .0 or binary float artifacts."""
    if value == 0:
        return "0"

    cleaned = float(f"{value:.12g}")
    if cleaned == 0:
        return "0"
    if cleaned.is_integer() and abs(cleaned) < 1e15:
        return str(int(cleaned))
    return f"{cleaned:.12g}"


def parse_number(raw_value: str, field_name: str) -> float:
    """Parse a user-supplied numeric string and reject NaN or Infinity."""
    text = raw_value.strip().replace(",", "")
    if not text:
        raise ValueError(f"Please enter a value for {field_name}.")

    try:
        number = float(text)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc

    if not math.isfinite(number):
        raise ValueError(f"{field_name} must be a finite number.")

    return number


def compute(operation: str, raw_num1: str, raw_num2: str) -> tuple[str, str]:
    """Run the selected calculation and return (expression, formatted_result)."""
    if operation not in OPERATIONS:
        raise ValueError("Please choose a valid operation.")

    a = parse_number(raw_num1, "First Number")
    a_text = format_number(a)

    if operation == "sqrt":
        if a < 0:
            raise ValueError("Cannot calculate the square root of a negative number.")
        result = math.sqrt(a)
        expression = f"√({a_text})"

    elif operation == "percent":
        if raw_num2.strip() == "":
            result = a / 100
            expression = f"{a_text}%"
        else:
            b = parse_number(raw_num2, "Second Number")
            b_text = format_number(b)
            result = (a / 100) * b
            expression = f"{a_text}% of {b_text}"

    else:
        b = parse_number(raw_num2, "Second Number")
        b_text = format_number(b)

        if operation == "add":
            result = a + b
            expression = f"{a_text} + {b_text}"
        elif operation == "subtract":
            result = a - b
            expression = f"{a_text} − {b_text}"
        elif operation == "multiply":
            result = a * b
            expression = f"{a_text} × {b_text}"
        elif operation == "divide":
            if b == 0:
                raise ZeroDivisionError("Cannot divide by zero. Enter a non-zero second number.")
            result = a / b
            expression = f"{a_text} ÷ {b_text}"
        elif operation == "power":
            if a < 0 and not b.is_integer():
                raise ValueError("Cannot raise a negative number to a fractional power.")
            if a == 0 and b < 0:
                raise ZeroDivisionError("Cannot raise zero to a negative power.")
            try:
                result = math.pow(a, b)
            except OverflowError as exc:
                raise OverflowError("Result is too large to display.") from exc
            expression = f"{a_text} ^ {b_text}"
        else:
            raise ValueError("Unsupported operation.")

    if not math.isfinite(result):
        raise OverflowError("Result is too large to display.")

    return expression, format_number(result)


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Professional Calculator</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap"
    rel="stylesheet"
  />
  <style>
    :root {
      --bg-canvas: #f3f4f6;
      --bg-surface: #ffffff;
      --bg-subtle: #f8f9fb;
      --bg-display: #0f172a;
      --border: #e2e6ec;
      --border-strong: #cbd2dc;
      --text-primary: #111827;
      --text-secondary: #525b6b;
      --text-muted: #6b7485;
      --text-display: #f8fafc;
      --text-display-muted: #94a3b8;
      --accent: #1d4ed8;
      --accent-hover: #1e40af;
      --accent-soft: #eff6ff;
      --accent-border: #bfdbfe;
      --error-bg: #fef2f2;
      --error-border: #fecaca;
      --error-text: #b91c1c;
      --shadow-card: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
      --radius-lg: 14px;
      --radius-md: 9px;
      --font-sans: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --font-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    }

    *,
    *::before,
    *::after {
      box-sizing: border-box;
    }

    html,
    body {
      margin: 0;
      padding: 0;
      background: var(--bg-canvas);
      color: var(--text-primary);
      font-family: var(--font-sans);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    body {
      min-height: 100vh;
      padding: 28px 16px 48px;
    }

    .page {
      max-width: 980px;
      margin: 0 auto;
    }

    .header {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px 24px;
      margin-bottom: 24px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border);
    }

    .header h1 {
      margin: 0;
      font-size: clamp(1.5rem, 2.5vw, 1.875rem);
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--text-primary);
      text-wrap: balance;
    }

    .header p {
      margin: 0;
      font-size: 0.9375rem;
      color: var(--text-secondary);
    }

    .workspace {
      display: grid;
      grid-template-columns: minmax(0, 1.18fr) minmax(0, 0.82fr);
      gap: 20px;
      align-items: stretch;
    }

    .card {
      background: var(--bg-surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-card);
      padding: 22px;
    }

    .history-card {
      display: flex;
      flex-direction: column;
    }

    /* Readout Display */
    .display {
      background: var(--bg-display);
      color: var(--text-display);
      border-radius: var(--radius-md);
      padding: 18px 20px;
      margin-bottom: 18px;
      min-height: 104px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      align-items: flex-end;
      text-align: right;
      overflow-wrap: anywhere;
    }

    .display-expression {
      font-family: var(--font-mono);
      font-size: 0.875rem;
      color: var(--text-display-muted);
      min-height: 1.35em;
      font-variant-numeric: tabular-nums;
    }

    .display-result {
      font-family: var(--font-mono);
      font-size: clamp(1.75rem, 4vw, 2.5rem);
      font-weight: 600;
      line-height: 1.15;
      letter-spacing: -0.02em;
      font-variant-numeric: tabular-nums;
      max-width: 100%;
    }

    .error-banner {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      padding: 12px 14px;
      margin-bottom: 18px;
      border-radius: var(--radius-md);
      background: var(--error-bg);
      border: 1px solid var(--error-border);
      color: var(--error-text);
      font-size: 0.875rem;
      font-weight: 500;
    }

    .error-label {
      font-weight: 700;
      white-space: nowrap;
      flex-shrink: 0;
    }

    /* Operation Radio Grid */
    .field-label {
      display: block;
      font-size: 0.8125rem;
      font-weight: 600;
      color: var(--text-secondary);
      margin-bottom: 8px;
    }

    .op-group {
      border: 0;
      margin: 0 0 18px;
      padding: 0;
    }

    .op-grid {
      display: grid;
      grid-template-columns: repeat(7, minmax(0, 1fr));
      gap: 7px;
    }

    .op-option {
      position: relative;
    }

    .op-option input[type="radio"] {
      position: absolute;
      opacity: 0;
      width: 1px;
      height: 1px;
      pointer-events: none;
    }

    .op-option label {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 2px;
      min-height: 54px;
      padding: 8px 6px;
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      background: var(--bg-subtle);
      color: var(--text-primary);
      cursor: pointer;
      user-select: none;
      transition: background-color 140ms ease, border-color 140ms ease, color 140ms ease,
        transform 120ms ease;
    }

    .op-option label:hover {
      border-color: var(--border-strong);
      background: #ffffff;
    }

    .op-option label:active {
      transform: scale(0.98);
    }

    .op-option input[type="radio"]:focus-visible + label {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }

    .op-option input[type="radio"]:checked + label {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }

    .op-symbol {
      font-family: var(--font-mono);
      font-size: 1.125rem;
      font-weight: 600;
      line-height: 1.1;
    }

    .op-name {
      font-size: 0.75rem;
      font-weight: 500;
      white-space: nowrap;
    }

    /* Number Inputs */
    .inputs-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }

    .field {
      display: flex;
      flex-direction: column;
    }

    .field.is-disabled {
      opacity: 0.55;
    }

    .field input[type="number"],
    .field input[type="text"] {
      width: 100%;
      min-height: 46px;
      padding: 10px 12px;
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-md);
      background: #ffffff;
      color: var(--text-primary);
      font-family: var(--font-mono);
      font-size: 1rem;
      font-variant-numeric: tabular-nums;
      transition: border-color 140ms ease, box-shadow 140ms ease;
    }

    .field input:focus {
      outline: none;
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.14);
    }

    .field input:disabled {
      background: var(--bg-subtle);
      cursor: not-allowed;
    }

    .field-hint {
      margin-top: 5px;
      font-size: 0.75rem;
      color: var(--text-muted);
      min-height: 1.2em;
    }

    /* Actions */
    .actions {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 46px;
      padding: 10px 18px;
      border-radius: var(--radius-md);
      font-family: var(--font-sans);
      font-size: 0.9375rem;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
      border: 1px solid transparent;
      transition: background-color 140ms ease, border-color 140ms ease, color 140ms ease,
        transform 120ms ease;
    }

    .btn:active:not(:disabled) {
      transform: scale(0.985);
    }

    .btn:focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }

    .btn-primary {
      flex: 1;
      background: var(--accent);
      color: #ffffff;
    }

    .btn-primary:hover {
      background: var(--accent-hover);
    }

    .btn-secondary {
      background: #ffffff;
      border-color: var(--border-strong);
      color: var(--text-primary);
    }

    .btn-secondary:hover {
      background: var(--bg-subtle);
    }

    .btn-clear-history {
      min-height: 36px;
      padding: 6px 12px;
      font-size: 0.8125rem;
      background: #ffffff;
      border-color: var(--border);
      color: var(--text-secondary);
    }

    .btn-clear-history:hover:not(:disabled) {
      border-color: var(--error-border);
      color: var(--error-text);
      background: var(--error-bg);
    }

    .btn-clear-history:disabled {
      opacity: 0.45;
      cursor: not-allowed;
    }

    /* History Panel */
    .history-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding-bottom: 14px;
      margin-bottom: 4px;
      border-bottom: 1px solid var(--border);
    }

    .history-title-group {
      display: flex;
      align-items: baseline;
      gap: 8px;
      min-width: 0;
    }

    .history-header h2 {
      margin: 0;
      font-size: 1rem;
      font-weight: 700;
      color: var(--text-primary);
    }

    .history-count {
      font-size: 0.8125rem;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }

    .history-list {
      list-style: none;
      margin: 0;
      padding: 0;
      flex: 1;
      max-height: 410px;
      overflow-y: auto;
    }

    .history-item + .history-item {
      border-top: 1px solid var(--border);
    }

    .history-reuse {
      width: 100%;
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 6px;
      margin: 0;
      border: 0;
      background: transparent;
      color: inherit;
      text-align: left;
      cursor: pointer;
      border-radius: 6px;
      font-family: var(--font-mono);
      font-variant-numeric: tabular-nums;
      transition: background-color 120ms ease;
    }

    .history-reuse:hover {
      background: var(--bg-subtle);
    }

    .history-reuse:focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: -2px;
    }

    .history-expr {
      font-size: 0.84rem;
      color: var(--text-secondary);
      overflow-wrap: anywhere;
    }

    .history-res {
      font-size: 0.9375rem;
      font-weight: 600;
      color: var(--text-primary);
      text-align: right;
      white-space: nowrap;
      flex-shrink: 0;
    }

    .history-empty {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 36px 12px;
      text-align: center;
      color: var(--text-muted);
      font-size: 0.9rem;
    }

    .history-empty strong {
      display: block;
      color: var(--text-secondary);
      font-weight: 600;
      margin-bottom: 4px;
    }

    .history-note {
      margin: auto 0 0;
      padding-top: 12px;
      border-top: 1px solid var(--border);
      font-size: 0.75rem;
      color: var(--text-muted);
    }

    /* Footer */
    .footer {
      margin-top: 22px;
      font-size: 0.8125rem;
      color: var(--text-muted);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 6px 16px;
    }

    @media (max-width: 780px) {
      .workspace {
        grid-template-columns: 1fr;
      }

      .history-list {
        max-height: 300px;
      }
    }

    @media (max-width: 560px) {
      .op-grid {
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 6px;
      }
    }

    @media (max-width: 480px) {
      body {
        padding: 18px 12px 36px;
      }

      .card {
        padding: 16px;
      }

      .op-option label {
        min-height: 52px;
        padding: 6px 4px;
      }

      .inputs-grid {
        grid-template-columns: 1fr;
      }
    }

    @media (prefers-reduced-motion: reduce) {
      *,
      *::before,
      *::after {
        transition-duration: 0.01ms !important;
      }
    }
  </style>
</head>
<body>
  <main class="page">
    <header class="header">
      <h1>Professional Calculator</h1>
      <p>Arithmetic, percentages, square roots, powers, and session history</p>
    </header>

    <div class="workspace">
      <section class="card" aria-label="Calculator">
        <div class="display" aria-live="polite">
          <div class="display-expression" id="display-expression">
            {% if error %}Check your input{% elif expression %}{{ expression }} ={% else %}Ready{% endif %}
          </div>
          <div class="display-result" id="display-result">
            {% if error %}—{% elif result is not none %}{{ result }}{% else %}0{% endif %}
          </div>
        </div>

        {% if error %}
        <div class="error-banner" role="alert">
          <span class="error-label">Error:</span>
          <span>{{ error }}</span>
        </div>
        {% endif %}

        <form method="post" action="{{ url_for('index') }}" id="calc-form" novalidate>
          <fieldset class="op-group">
            <legend class="field-label">Operation</legend>
            <div class="op-grid">
              {% for key, meta in operations.items() %}
              <div class="op-option">
                <input
                  type="radio"
                  id="op-{{ key }}"
                  name="operation"
                  value="{{ key }}"
                  {% if selected_op == key %}checked{% endif %}
                />
                <label for="op-{{ key }}">
                  <span class="op-symbol" aria-hidden="true">{{ meta.symbol }}</span>
                  <span class="op-name">{{ meta.label }}</span>
                </label>
              </div>
              {% endfor %}
            </div>
          </fieldset>

          <div class="inputs-grid">
            <div class="field">
              <label class="field-label" for="num1" id="num1-label">First Number</label>
              <input
                type="text"
                inputmode="decimal"
                id="num1"
                name="num1"
                value="{{ num1 }}"
                placeholder="e.g. 24"
                autocomplete="off"
                required
              />
              <span class="field-hint" id="num1-hint">Supports decimals and negative values</span>
            </div>

            <div class="field" id="num2-wrapper">
              <label class="field-label" for="num2" id="num2-label">Second Number</label>
              <input
                type="text"
                inputmode="decimal"
                id="num2"
                name="num2"
                value="{{ num2 }}"
                placeholder="e.g. 6"
                autocomplete="off"
              />
              <span class="field-hint" id="num2-hint">Required for this operation</span>
            </div>
          </div>

          <div class="actions">
            <button type="submit" class="btn btn-primary">Calculate</button>
            <button type="button" class="btn btn-secondary" id="reset-btn">Clear</button>
          </div>
        </form>
      </section>

      <section class="card history-card" aria-label="Calculation history">
        <div class="history-header">
          <div class="history-title-group">
            <h2>History</h2>
            <span class="history-count">
              {{ history | length }} saved
            </span>
          </div>
          <form method="post" action="{{ url_for('clear_history') }}">
            <button
              type="submit"
              class="btn btn-clear-history"
              {% if not history %}disabled{% endif %}
            >
              Clear History
            </button>
          </form>
        </div>

        {% if history %}
        <ul class="history-list">
          {% for item in history %}
          <li class="history-item">
            <button
              type="button"
              class="history-reuse"
              data-result="{{ item.result }}"
              title="Use {{ item.result }} as First Number"
              aria-label="Reuse result {{ item.result }} from {{ item.expression }}"
            >
              <span class="history-expr">{{ item.expression }}</span>
              <span class="history-res">= {{ item.result }}</span>
            </button>
          </li>
          {% endfor %}
        </ul>
        <p class="history-note">Click any row to copy its result into First Number.</p>
        {% else %}
        <div class="history-empty">
          <strong>No calculations yet</strong>
          Results appear here automatically as you calculate.
        </div>
        {% endif %}
      </section>
    </div>

    <footer class="footer">
      <span>Keyboard tip: press Enter to calculate.</span>
      <span>Session history stores your last 20 calculations.</span>
    </footer>
  </main>

  <script>
    (function () {
      const form = document.getElementById("calc-form");
      const num1 = document.getElementById("num1");
      const num2 = document.getElementById("num2");
      const num1Label = document.getElementById("num1-label");
      const num1Hint = document.getElementById("num1-hint");
      const num2Label = document.getElementById("num2-label");
      const num2Hint = document.getElementById("num2-hint");
      const num2Wrapper = document.getElementById("num2-wrapper");
      const resetBtn = document.getElementById("reset-btn");
      const opInputs = form.querySelectorAll('input[name="operation"]');

      function syncOperationUI() {
        const checked = form.querySelector('input[name="operation"]:checked');
        const op = checked ? checked.value : "add";

        if (op === "sqrt") {
          num1Label.textContent = "Number";
          num1Hint.textContent = "Must be zero or positive";
          num2Label.textContent = "Second Number";
          num2Hint.textContent = "Not used for square root";
          num2.disabled = true;
          num2Wrapper.classList.add("is-disabled");
        } else if (op === "percent") {
          num1Label.textContent = "Percentage (%)";
          num1Hint.textContent = "Example: 25 for 25%";
          num2Label.textContent = "Of Value (optional)";
          num2Hint.textContent = "Leave blank to divide by 100";
          num2.disabled = false;
          num2Wrapper.classList.remove("is-disabled");
        } else if (op === "power") {
          num1Label.textContent = "Base";
          num1Hint.textContent = "The starting number";
          num2Label.textContent = "Exponent";
          num2Hint.textContent = "Example: 3 for cubed";
          num2.disabled = false;
          num2Wrapper.classList.remove("is-disabled");
        } else {
          num1Label.textContent = "First Number";
          num1Hint.textContent = "Supports decimals and negative values";
          num2Label.textContent = "Second Number";
          num2Hint.textContent =
            op === "divide" ? "Must not be zero" : "Required for this operation";
          num2.disabled = false;
          num2Wrapper.classList.remove("is-disabled");
        }
      }

      opInputs.forEach(function (input) {
        input.addEventListener("change", syncOperationUI);
      });

      resetBtn.addEventListener("click", function () {
        num1.value = "";
        num2.value = "";
        num1.focus();
      });

      document.querySelectorAll(".history-reuse").forEach(function (btn) {
        btn.addEventListener("click", function () {
          num1.value = btn.getAttribute("data-result") || "";
          num1.focus();
        });
      });

      syncOperationUI();
    })();
  </script>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        operation = request.form.get("operation", "add").strip()
        raw_num1 = request.form.get("num1", "")
        raw_num2 = request.form.get("num2", "")

        session["last_op"] = operation if operation in OPERATIONS else "add"
        session["last_num1"] = raw_num1
        session["last_num2"] = raw_num2

        try:
            expression, result = compute(operation, raw_num1, raw_num2)
            session["last_expression"] = expression
            session["last_result"] = result
            session["last_error"] = None

            history = session.get("history", [])
            history.insert(0, {"expression": expression, "result": result})
            session["history"] = history[:MAX_HISTORY_ITEMS]
        except (ValueError, ZeroDivisionError, OverflowError) as exc:
            session["last_error"] = str(exc)
            session["last_expression"] = ""
            session["last_result"] = None

        return redirect(url_for("index"))

    return render_template_string(
        HTML_TEMPLATE,
        operations=OPERATIONS,
        selected_op=session.get("last_op", "add"),
        num1=session.get("last_num1", ""),
        num2=session.get("last_num2", ""),
        expression=session.get("last_expression", ""),
        result=session.get("last_result", None),
        error=session.get("last_error", None),
        history=session.get("history", []),
    )


@app.route("/clear", methods=["POST"])
def clear_history():
    session["history"] = []
    session["last_expression"] = ""
    session["last_result"] = None
    session["last_error"] = None
    session["last_num1"] = ""
    session["last_num2"] = ""
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
