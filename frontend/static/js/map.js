document.addEventListener("DOMContentLoaded", () => {
    const mapElement = document.getElementById("community-map");
    if (!mapElement || typeof L === "undefined") return;

    const map = L.map("community-map", {
        zoomControl: false,
        scrollWheelZoom: false
    }).setView([20.6767, -103.3475], 13);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    const colors = {
        padrino: "#317da3",
        grupo: "#4c9b55",
        evento: "#e56d31",
        recurso: "#8656ad"
    };

    const pins = window.COMMUNITY_PINS || [];

    pins.forEach(pin => {
        const color = colors[pin.type] || "#317da3";

        const icon = L.divIcon({
            className: "custom-map-pin",
            html: `<span style="
                display:block;
                width:18px;
                height:18px;
                border-radius:50% 50% 50% 0;
                transform:rotate(-45deg);
                background:${color};
                border:3px solid white;
                box-shadow:0 2px 7px rgba(0,0,0,.25);
            "></span>`,
            iconSize: [18, 18],
            iconAnchor: [9, 18]
        });

        L.marker([pin.lat, pin.lng], { icon })
            .addTo(map)
            .bindPopup(`<strong>${pin.label}</strong>`);
    });
});
