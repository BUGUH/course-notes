"""Restore only screened public documents and render the static Pages site."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile

from render_pages import make
from pdf_library import install

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT/"docs"
CAT = json.loads((ROOT/"catalog.json").read_text(encoding="utf-8"))
BASE = "https://github.com/BUGUH/course-notes/releases/download/"
def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1<<20),b""):
            h.update(chunk)
    return h.hexdigest()

# Exact source-bound native glyphs from reviewed graph and geometry notes; no general SVG input.
NATIVE_GLYPH_ASSETS = frozenset(('10ca9e8addfff92456af239be3275c626a46f0c0dd79579837022a1e648ca630.svg', '28c7fdc9b09df398194fb63f1f95c72dcc2eb33596a9322ecaf214638553d9d3.svg', '31ed76d8a7ac75eb175c85f0c6919c685efc6741800d2577c9bae35797c69f1a.svg', '3baf872b5e69a4823576a7651d4c8e6ea6729510203153c9cc8ff0da7e0fe82c.svg', '3e725fdaab5056ef3b13eb73c89541cd91e6de659abb4b08b67a4e12456feb39.svg', '66b6bf5528dc0e7d9fd985ab9872527ff656a5bd4daea1b821303d4ebf3d48c2.svg', '7f825e81456e80d762a5313022521e8f545100fe63707444811305b462acfccc.svg', '878f687540def36f39d7a774494b626904f7f534a0a4b7170489251cfc658797.svg', '978c8040788faef4d7b529287275a1b7436b2b8e04199d1b6e05649f3011a45c.svg', 'aa29b261a6ab66c219e2763fb24a3ee0560c17a1df08e77edae50081eb76c584.svg', 'b2420e64e38b189527ad4f860d3a1f58a9a006ec36b7a98036a356d5de7a4eca.svg', 'ba994d3bafbaff25e334ee051bd44fa1211f4dddaac24d54fa659550e2e52990.svg', 'c7caaf43da990efdd8254eca698d1786207e37aaf36cbcbdf4d432502ff90675.svg', 'd5bf443c157f52ef698128e18e8b20fa4fb71168d8d3f748243fb5b44cc931b9.svg', 'ff927aae04c6b0c00904acd8ab6ca81178bf12cd0b70a41593c0ca7edaaf8363.svg'))

def restore(pack):
    url = BASE + CAT["tag"] + "/" + pack["name"]
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder)/"pack.zip"
        for attempt in range(4):
            try:
                local=os.environ.get("COURSE_NOTES_PACKS_DIR")
                if local:
                    source=Path(local)/pack["name"]
                    if not source.is_file():raise FileNotFoundError(source)
                    shutil.copyfile(source,archive)
                else:
                    with urllib.request.urlopen(url, timeout=180) as source, archive.open("wb") as out:
                        shutil.copyfileobj(source,out)
                if sha(archive) != pack["sha"]: raise ValueError("Bundle digest mismatch")
                break
            except OSError:
                if attempt==3: raise
                time.sleep(2**attempt)
        with zipfile.ZipFile(archive) as z:
            if set(z.namelist())!=set(pack["members"]): raise ValueError("Unexpected bundle contents")
            for name, expected in pack["members"].items():
                if not re.fullmatch(r"[0-9a-f]{64}\.(pdf|zip|tex|goodnotes|html|png|jpg|webp)",name) and name not in NATIVE_GLYPH_ASSETS: raise ValueError("Invalid asset name")
                dst=DOCS/"files"/name
                with z.open(name) as src,dst.open("wb") as out: shutil.copyfileobj(src,out)
                if sha(dst)!=expected: raise ValueError("Asset digest mismatch")

def compile_preview(row, folder):
    input_file = DOCS/row["url"]
    if not input_file.is_file(): return None
    job = Path(folder)/row["id"]
    job.mkdir()
    if input_file.suffix == ".zip":
        with zipfile.ZipFile(input_file) as z:
            seen=set()
            for member in z.infolist():
                key=PurePosixPath(member.filename)
                if key.is_absolute() or ".." in key.parts or "\\" in member.filename or key in seen:
                    raise ValueError("Invalid source path")
                seen.add(key)
                z.extract(member,job)
        main = (job/row["main"]).resolve()
    else:
        main = job/"main.tex"
        shutil.copyfile(input_file,main)
    if not main.is_relative_to(job) or not main.is_file(): return None
    commands=[]
    if shutil.which("tectonic"):
        commands.append(["tectonic","-X","compile","--untrusted","--keep-logs",main.name])
    if shutil.which("latexmk"):
        commands.append(["latexmk","-xelatex","-no-shell-escape","-interaction=nonstopmode","-halt-on-error",main.name])
    pdf=main.with_suffix(".pdf")
    for cmd in commands:
        try:
            result=subprocess.run(cmd,cwd=main.parent,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,timeout=140,env=dict(os.environ,openin_any="p",openout_any="p"))
        except (OSError,subprocess.TimeoutExpired):
            continue
        if result.returncode==0 and pdf.is_file():break
    else:
        print("Source download available, local compiler required:",row["id"],flush=True)
        return None
    if pdf.stat().st_size > 32_000_000:return None
    info = subprocess.run(["pdfinfo",str(pdf)],capture_output=True,text=True,check=True)
    pages = re.search(r"(?m)^Pages:\s+(\d+)",info.stdout)
    if not pages or row["pages"] and int(pages[1])!=row["pages"]:
        print("Preview omitted due to page count:",row["id"],flush=True)
        return None
    log = main.with_suffix(".log").read_text(encoding="utf-8",errors="replace")
    if row["id"] in {"ddc2bf87293bc0a505e9","752869f83016bb29fce4"}:
        log="\n".join(line for line in log.splitlines() if not ("Missing character:" in line and "in font nullfont!" in line))
    if re.search(r"Missing character:|There were undefined references|Citation .* undefined",log):
        print("Preview omitted due to typesetting warnings:",row["id"],flush=True)
        return None
    name="previews/"+row["id"]+".pdf"
    shutil.copyfile(pdf,DOCS/name)
    return name

def reference_previews(rows, folder, target):
    published=CAT.get("reading_bundle",{})
    seed = os.environ.get("PREVIEW_SEED") or published.get("name","")
    if published and seed!=published["name"]:raise ValueError("Reading bundle differs from the catalogue")
    if seed and not re.fullmatch(r"reading-copies-[0-9a-f]{16}\.zip",seed):
        raise ValueError("Invalid reference bundle")
    archive = None
    fallback = Path(folder)/"reference.zip"
    for row in rows:
        if row["id"] in target: continue
        label=row["id"]+".pdf"
        rel="previews/"+label
        dst=DOCS/rel
        expected=row["preview_sha256"]
        try:
            if seed:raise OSError("Using verified reference bundle")
            uri="https://buguh.github.io/course-notes/"+rel
            with urllib.request.urlopen(uri,timeout=10) as src,dst.open("wb") as out:
                shutil.copyfileobj(src,out)
            if sha(dst)==expected:
                target[row["id"]]=rel
                continue
        except OSError:
            pass
        if dst.exists():dst.unlink()
        if not seed: continue
        if archive is None:
            with urllib.request.urlopen(BASE+CAT["tag"]+"/"+seed,timeout=120) as src,fallback.open("wb") as out:
                shutil.copyfileobj(src,out)
            if published and sha(fallback)!=published["sha"]:raise ValueError("Reading bundle digest mismatch")
            archive=zipfile.ZipFile(fallback)
        with archive.open(label) as src,dst.open("wb") as out:shutil.copyfileobj(src,out)
        if sha(dst)!=expected:raise ValueError("Reference digest mismatch "+label)
        target[row["id"]]=rel
    if archive: archive.close()

def run():
    install(DOCS)
    for directory in ("files","previews"):
        (DOCS/directory).mkdir(exist_ok=True,parents=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(restore,CAT["packs"]))
    # Move the one PDF payload to its established reading URL; do not make a
    # second copy under files/. Source fingerprints remain separate metadata.
    relocated=set()
    for row in CAT["items"]:
        name=row.get("asset_name")
        if not name:continue
        if row["format"]!="PDF" or not re.fullmatch(r"[0-9a-f]{20}",row["id"]):
            raise ValueError("Invalid reading-copy identity")
        if name!=row["sha256"]+".pdf" or row["url"] not in ("previews/"+row["id"]+".pdf","files/"+name) or name in relocated:
            raise ValueError("Invalid reading-copy location")
        source=DOCS/"files"/name;target=DOCS/row["url"]
        if sha(source)!=row["sha256"]:raise ValueError("Reading-copy digest mismatch")
        if source!=target:source.replace(target)
        relocated.add(name)
    previews = {r["id"]:r["existing_preview"] for r in CAT["items"] if r.get("existing_preview")}
    tasks = [r for r in CAT["items"] if r["format"]=="LaTeX" and r["id"] not in previews]
    with tempfile.TemporaryDirectory() as folder:
        reference_previews(tasks,folder,previews)
    missing = [r for r in tasks if r["id"] not in previews]
    if shutil.which("latexmk") and missing:
        with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            for r, path in zip(missing,pool.map(lambda r:compile_preview(r,folder),missing)):
                if path: previews[r["id"]]=path
    if any(r["id"] not in previews for r in tasks):raise RuntimeError("Could not reproduce every reading copy")
    for row in tasks:
        if sha(DOCS/previews[row["id"]])!=row["preview_sha256"]:raise ValueError("Reading copy differs from approved PDF")
    make(DOCS,CAT,previews)
    for row in CAT["items"]:
        if not row["url"].startswith("https://") and (not (DOCS/row["url"]).is_file() or sha(DOCS/row["url"])!=row["sha256"]):
            raise ValueError("Broken download "+row["id"])
    total=sum(f.stat().st_size for f in DOCS.rglob("*") if f.is_file())
    if total>=1_000_000_000: raise RuntimeError("Published site exceeds Pages capacity")
    summary=dict(items=len(CAT["items"]),archive_bytes=sum(r["bytes"] for r in CAT["items"]),site_bytes=total,previews=previews)
    (DOCS/"publication.json").write_text(json.dumps(summary,ensure_ascii=False),encoding="utf-8")
    print(f"Published {len(CAT['items'])} items, {len(previews)} additional PDF readers, {total} bytes")
if __name__=="__main__": run()

