console.info("Librería: base.js cargado");

const anioPie = document.getElementById("anio-pie");
if (anioPie) {
  const anio = String(new Date().getFullYear());
  anioPie.textContent = anio;
  anioPie.dateTime = anio;
}

for (const enlace of document.querySelectorAll(".navbar .nav-link")) {
  if (enlace.pathname === window.location.pathname) {
    enlace.classList.add("active");
    enlace.setAttribute("aria-current", "page");
  }
}
