import streamlit.components.v1 as components


def forzar_espanol():
    components.html(
        """
<script>
const doc = window.parent.document;
doc.documentElement.lang = "es";
doc.documentElement.setAttribute("translate", "no");
if (!doc.querySelector('meta[name="google"]')) {
    const meta = doc.createElement("meta");
    meta.name = "google";
    meta.content = "notranslate";
    doc.head.appendChild(meta);
}
</script>
""",
        height=0,
    )