function showToast(message) {
    const existing = document.querySelector(".toast");
    if (existing) existing.remove();

    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => toast.remove(), 2600);
}

function scrollCarousel(id, direction = 1) {
    const element = document.getElementById(id);
    if (!element) return;

    element.scrollBy({
        left: direction * Math.min(element.clientWidth * 0.8, 400),
        behavior: "smooth"
    });
}

function toggleAnswer(button) {
    button.classList.toggle("open");
}

function startSobrietyCounter(startDateString) {
    const start = new Date(startDateString);

    function update() {
        const now = new Date();

        if (Number.isNaN(start.getTime()) || start > now) return;

        let years = now.getFullYear() - start.getFullYear();
        let months = now.getMonth() - start.getMonth();
        let days = now.getDate() - start.getDate();

        if (days < 0) {
            months -= 1;
            const previousMonthLastDay = new Date(
                now.getFullYear(),
                now.getMonth(),
                0
            ).getDate();
            days += previousMonthLastDay;
        }

        if (months < 0) {
            years -= 1;
            months += 12;
        }

        const anchor = new Date(start);
        anchor.setFullYear(start.getFullYear() + years);
        anchor.setMonth(start.getMonth() + months);
        anchor.setDate(start.getDate() + days);

        let remainingMs = now - anchor;
        const hours = Math.floor(remainingMs / 3600000);
        remainingMs %= 3600000;
        const seconds = Math.floor(remainingMs / 1000);

        setText("years", years);
        setText("months", months);
        setText("days", days);
        setText("hours", hours);
        setText("seconds", seconds);
    }

    update();
    setInterval(update, 1000);
}

function setText(id, value) {
    const element = document.getElementById(id);
    if (element) element.textContent = value;
}

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("questionForm");

    if (form) {
        form.addEventListener("submit", async (event) => {
            event.preventDefault();

            const input = document.getElementById("questionInput");
            const question = input.value.trim();

            if (!question) return;

            const body = new URLSearchParams();
            body.append("question", question);

            try {
                const response = await fetch("/api/questions", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/x-www-form-urlencoded"
                    },
                    body
                });

                const result = await response.json();
                showToast(result.message || "Pregunta enviada.");
                input.value = "";
            } catch (error) {
                showToast("No fue posible enviar la pregunta.");
            }
        });
    }

    const menuButton = document.getElementById("menuButton");
    if (menuButton) {
        menuButton.addEventListener("click", () => {
            showToast("Menú disponible para configuración y cuenta.");
        });
    }
});
