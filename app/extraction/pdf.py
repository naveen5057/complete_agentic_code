from app.observability.tracing import traced
from app.core.config import ROOT
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
import pytesseract


def pages(item):
    return sorted({p.page_no for p in getattr(item, "prov", [])})


@traced("extraction.pdf.extract")
def extract(path, document_id):
    options = PdfPipelineOptions()
    options.do_ocr = True
    options.do_table_structure = True
    options.generate_picture_images = True
    options.images_scale = 2.0
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
    )
    result = converter.convert(path, raises_on_error=True)
    if result.status.value != "success":
        raise RuntimeError(f"Incomplete conversion: {result.status}")
    doc = result.document
    sections, tables = [], []
    heading = ""
    table_no = 0
    picture_no = 0
    image_dir = ROOT / "output" / document_id
    image_dir.mkdir(parents=True, exist_ok=True)
    for item, _ in doc.iterate_items():
        label = item.label.value
        meta = {
            "filename": path.name,
            "pages": pages(item),
            "section": heading,
            "source_ref": item.self_ref,
            "type": label,
        }
        if label in ("title", "section_header"):
            heading = item.text
            meta["section"] = heading
        if label == "table":
            table_no += 1
            df = item.export_to_dataframe(doc=doc)
            headers = [str(c) for c in df.columns]
            rows = [
                [str(v) for v in row] for row in df.itertuples(index=False, name=None)
            ]
            meta.update(type="table", table_number=table_no, verified=False)
            tables.append((table_no, {"headers": headers, "rows": rows}, meta.copy()))
            # Repeat column headers for each row; keep original table separately.
            for i, row in enumerate(rows, 1):
                content = " | ".join(f"{h}: {v}" for h, v in zip(headers, row))
                sections.append((content, dict(meta, row_number=i)))
        elif label == "picture":
            picture_no += 1
            image = item.get_image(doc)
            if image is not None:
                image_path = image_dir / f"picture_{picture_no}.png"
                image.save(image_path)
                text = pytesseract.image_to_string(image).strip()
                if text:
                    sections.append(
                        (
                            text,
                            dict(
                                meta,
                                type="image_ocr",
                                image_path=str(image_path),
                                verified=False,
                            ),
                        )
                    )
        elif getattr(item, "text", "").strip():
            sections.append((item.text.strip(), meta))
    return sections, tables
