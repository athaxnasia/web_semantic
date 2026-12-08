from flask import Flask, render_template, request, jsonify, abort
from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, OWL
from rdflib.plugins.sparql import prepareQuery
import owlrl

app = Flask(__name__)

BASE = Namespace("http://www.semanticweb.org/PerlengkapanKos#")
ONTOLOGY_PATH = "data/PerlengkapanKos.owl"


def load_graph(reasoning=False):
    graph = Graph()
    graph.parse(ONTOLOGY_PATH, format="xml")
    if reasoning:
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graph)
    return graph


# Cache: dihitung sekali saat aplikasi start (restart jika file .owl berubah)
G_ASLI = load_graph()
G_INFER = load_graph(reasoning=True)


def q(sparql):
    return prepareQuery(sparql, initNs={"ex": BASE, "owl": OWL})


# param = variabel yang diisi lewat initBindings, pilihan = isi dropdown
FITUR = {
    "paket": {
        "judul": "Isi paket kos", "param": "paket", "pilihan": "PaketKos",
        "query": """SELECT DISTINCT ?nama ?harga ?daya WHERE {
    ?paket ex:hasPerlengkapan ?item .
    ?item ex:nama ?nama ; ex:harga ?harga ; ex:daya_watt ?daya .
} ORDER BY ?nama"""},
    "kategori": {
        "judul": "Perlengkapan per kategori (subClassOf)", "param": "kategori", "pilihan": "kategori",
        "query": """SELECT DISTINCT ?nama ?harga WHERE {
    ?item a ?kategori ; ex:nama ?nama ; ex:harga ?harga .
} ORDER BY ?nama"""},
    "pemilik": {
        "judul": "Siapa pemilik barang ini (inverseOf)", "param": "item", "pilihan": "JenisPerlengkapan",
        "query": """SELECT DISTINCT ?pemilik ?namaPaket WHERE {
    ?item ex:termasukDalamPaket ?paket .
    ?paket ex:dimilikiOleh ?anak ; ex:nama ?namaPaket .
    ?anak ex:nama ?pemilik .
} ORDER BY ?pemilik"""},
    "kamar": {
        "judul": "Penghuni kamar", "param": "kamar", "pilihan": "KamarKos",
        "query": """SELECT DISTINCT ?penghuni WHERE {
    ?anak ex:menempatiKamar ?kamar ; ex:nama ?penghuni .
} ORDER BY ?penghuni"""},
    "lokasi": {
        "judul": "Lokasi anak kos (beradaDi, transitive)", "param": "anak", "pilihan": "AnakKos",
        "query": """SELECT DISTINCT ?kamar ?lokasi WHERE {
    ?anak ex:menempatiKamar ?k .
    ?k ex:nama ?kamar ; ex:beradaDi ?l .
    ?l ex:nama ?lokasi .
} ORDER BY ?lokasi"""},
    "total": {
        "judul": "Total harga dan daya per paket", "param": None, "pilihan": None,
        "query": """SELECT ?namaPaket (COUNT(?item) AS ?jumlah) (SUM(?harga) AS ?totalHarga) (SUM(?daya) AS ?totalDaya) WHERE {
    ?paket a ex:PaketKos ; ex:nama ?namaPaket ; ex:hasPerlengkapan ?item .
    ?item ex:harga ?harga ; ex:daya_watt ?daya .
} GROUP BY ?paket ?namaPaket ORDER BY ?totalHarga"""},
    "hemat": {
        "judul": "Barang dengan daya maksimal (FILTER)", "param": "maks", "pilihan": "angka",
        "query": """SELECT DISTINCT ?nama ?daya WHERE {
    ?item ex:nama ?nama ; ex:daya_watt ?daya .
    FILTER(?daya <= ?maks)
} ORDER BY ?daya ?nama"""},
}
for f in FITUR.values():
    f["prepared"] = q(f["query"])

QUERY_KUALITAS = """SELECT ?individu WHERE {
    ?individu a owl:NamedIndividual .
    FILTER NOT EXISTS { ?individu ex:nama ?nama }
}"""


def lokal(value):
    return str(value).split("#")[-1]


def individu(kelas):
    return sorted(lokal(s) for s in G_INFER.subjects(RDF.type, BASE[kelas])
                  if isinstance(s, URIRef))


def daftar_kategori():
    return sorted(lokal(s) for s in G_INFER.subjects(RDFS.subClassOf, BASE.JenisPerlengkapan)
                  if isinstance(s, URIRef) and str(s).startswith(str(BASE)))


def pilihan(fitur):
    jenis = FITUR[fitur]["pilihan"]
    if jenis is None:
        return []
    if jenis == "kategori":
        return daftar_kategori()
    if jenis == "angka":
        return ["0", "50", "300", "500"]
    return individu(jenis)


def jalankan(fitur, name, graph):
    f = FITUR[fitur]
    bindings = {}
    if f["param"]:
        # tolak nilai di luar dropdown (juga mencegah parameter kosong)
        if name not in pilihan(fitur):
            abort(400, "Parameter 'name' tidak valid")
        bindings[f["param"]] = Literal(int(name)) if f["pilihan"] == "angka" else BASE[name]
    hasil = graph.query(f["prepared"], initBindings=bindings)
    kolom = [str(v) for v in hasil.vars]
    baris = [[lokal(v) if isinstance(v, URIRef) else str(v) for v in row] for row in hasil]
    return kolom, baris


def buat_jsonld(judul, kolom, baris):
    """Ubah hasil kueri menjadi data terstruktur schema.org (ItemList)."""
    elemen = []
    for posisi, b in enumerate(baris, 1):
        d = dict(zip(kolom, b))
        if "pemilik" in d or "penghuni" in d:
            item = {"@type": "Person", "name": d.get("pemilik") or d.get("penghuni")}
        elif "lokasi" in d:
            item = {"@type": "Place", "name": d["lokasi"]}
        else:
            item = {"@type": "Product", "name": d.get("nama") or d.get("namaPaket")}
            harga = d.get("harga") or d.get("totalHarga")
            if harga:
                item["offers"] = {"@type": "Offer", "price": harga, "priceCurrency": "IDR"}
            daya = d.get("daya") or d.get("totalDaya")
            if daya:
                item["additionalProperty"] = {"@type": "PropertyValue", "name": "daya",
                                              "value": daya, "unitText": "watt"}
        elemen.append({"@type": "ListItem", "position": posisi, "item": item})
    return {"@context": "https://schema.org", "@type": "ItemList",
            "name": judul, "itemListElement": elemen}


@app.route("/")
def index():
    menu = [(key, f["judul"], pilihan(key)) for key, f in FITUR.items()]
    return render_template("index.html", menu=menu, ontology_path=ONTOLOGY_PATH)


@app.route("/paket", defaults={"fitur": "paket"})
@app.route("/kategori", defaults={"fitur": "kategori"})
@app.route("/pemilik", defaults={"fitur": "pemilik"})
@app.route("/kamar", defaults={"fitur": "kamar"})
@app.route("/lokasi", defaults={"fitur": "lokasi"})
@app.route("/total", defaults={"fitur": "total"})
@app.route("/hemat", defaults={"fitur": "hemat"})
def hasil(fitur):
    name = request.args.get("name", "")
    kolom, baris = jalankan(fitur, name, G_INFER)
    return render_template("result.html", title=FITUR[fitur]["judul"], fitur=fitur,
                           name=name, kolom=kolom, baris=baris, query=FITUR[fitur]["query"],
                           jsonld=buat_jsonld(FITUR[fitur]["judul"], kolom, baris))


@app.route("/banding")
def banding():
    fitur = request.args.get("fitur", "")
    if fitur not in FITUR:
        abort(404)
    name = request.args.get("name", "")
    kolom, sebelum = jalankan(fitur, name, G_ASLI)
    _, sesudah = jalankan(fitur, name, G_INFER)
    return render_template("banding.html", title=FITUR[fitur]["judul"], name=name,
                           kolom=kolom, sebelum=sebelum, sesudah=sesudah,
                           query=FITUR[fitur]["query"])


@app.route("/api/<fitur>")
def api(fitur):
    if fitur not in FITUR:
        abort(404)
    name = request.args.get("name", "")
    kolom, baris = jalankan(fitur, name, G_INFER)
    return jsonify(fitur=fitur, name=name, hasil=[dict(zip(kolom, b)) for b in baris])


@app.route("/kualitas")
def kualitas():
    baris = [[lokal(r.individu)] for r in G_ASLI.query(q(QUERY_KUALITAS))]
    return render_template("result.html", title="Pemeriksaan kualitas: individu tanpa nama",
                           fitur=None, name="", kolom=["individu"], baris=baris,
                           query=QUERY_KUALITAS)


if __name__ == "__main__":
    app.run(debug=True)
