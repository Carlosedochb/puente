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
    const dateMatch = /^(\d{4})-(\d{2})-(\d{2})/.exec(startDateString);
    if (!dateMatch) return;

    const startYear = Number(dateMatch[1]);
    const startMonth = Number(dateMatch[2]) - 1;
    const startDay = Number(dateMatch[3]);
    const start = new Date(Date.UTC(startYear, startMonth, startDay));

    if (start.getUTCFullYear() !== startYear
        || start.getUTCMonth() !== startMonth
        || start.getUTCDate() !== startDay) return;

    function addCalendarYears(base, years) {
        const targetYear = base.getUTCFullYear() + years;
        const lastDay = new Date(Date.UTC(targetYear, base.getUTCMonth() + 1, 0)).getUTCDate();
        return new Date(Date.UTC(targetYear, base.getUTCMonth(), Math.min(startDay, lastDay)));
    }

    function addCalendarMonths(base, months) {
        const totalMonths = base.getUTCFullYear() * 12 + base.getUTCMonth() + months;
        const targetYear = Math.floor(totalMonths / 12);
        const targetMonth = totalMonths % 12;
        const lastDay = new Date(Date.UTC(targetYear, targetMonth + 1, 0)).getUTCDate();
        return new Date(Date.UTC(targetYear, targetMonth, Math.min(startDay, lastDay)));
    }

    function update() {
        const localNow = new Date();
        const now = new Date(Date.UTC(
            localNow.getFullYear(),
            localNow.getMonth(),
            localNow.getDate(),
            localNow.getHours(),
            localNow.getMinutes(),
            localNow.getSeconds()
        ));

        if (Number.isNaN(start.getTime()) || start > now) {
            setText("years", 0);
            setText("months", 0);
            setText("days", 0);
            setText("hours", 0);
            setText("minutes", 0);
            setText("seconds", 0);
            return;
        }

        let years = now.getUTCFullYear() - start.getUTCFullYear();
        if (addCalendarYears(start, years) > now) years -= 1;

        let months = (
            (now.getUTCFullYear() - start.getUTCFullYear()) * 12
            + now.getUTCMonth() - start.getUTCMonth()
        );
        months -= years * 12;
        while (months > 0 && addCalendarMonths(addCalendarYears(start, years), months) > now) {
            months -= 1;
        }

        const anchor = addCalendarMonths(addCalendarYears(start, years), months);
        let remainingMs = Math.max(0, now.getTime() - anchor.getTime());

        const days = Math.floor(remainingMs / 86400000);
        remainingMs -= days * 86400000;
        const hours = Math.floor(remainingMs / 3600000);
        remainingMs -= hours * 3600000;
        const minutes = Math.floor(remainingMs / 60000);
        remainingMs -= minutes * 60000;
        const seconds = Math.floor(remainingMs / 1000);

        setText("years", years);
        setText("months", months);
        setText("days", days);
        setText("hours", hours);
        setText("minutes", minutes);
        setText("seconds", seconds);
    }

    update();
    setInterval(update, 1000);
}

function setText(id, value) {
    const element = document.getElementById(id);
    if (!element) return;

    const limits = {
        years: Infinity,
        months: 11,
        days: 31,
        hours: 23,
        minutes: 59,
        seconds: 59
    };
    const numericValue = Number.isFinite(value) ? Math.trunc(value) : 0;
    const safeValue = Math.max(0, Math.min(limits[id] ?? Infinity, numericValue));
    element.textContent = String(safeValue);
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
