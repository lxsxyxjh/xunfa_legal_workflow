#!/usr/bin/env python3
"""诉讼与行政复议证据材料PDF组卷（WPS原生右下角页码）及标准Word证据目录构建模块。"""

import io
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def _parse_page_spec(spec, total):
    """解析 1-based 页码筛选表达式（如 '1-3,5'），返回 0-based 索引列表。"""
    if not spec:
        return list(range(total))
    indices = []
    for part in str(spec).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start = max(1, int(a.strip()))
            end = min(total, int(b.strip()))
            indices.extend(range(start - 1, end))
        else:
            p = int(part)
            if 1 <= p <= total:
                indices.append(p - 1)
    return indices


def _append_image_page(raw_pdf, img_path, extra_rotate=0):
    import pymupdf
    from PIL import Image, ImageOps

    with Image.open(img_path) as raw_im:
        im = ImageOps.exif_transpose(raw_im).convert("RGB")
        if extra_rotate:
            # PIL rotate 为逆时针，与 PDF/顺时针角度转换：-extra_rotate 表示顺时针旋转
            im = im.rotate(-int(extra_rotate), expand=True)
        w_px, h_px = im.size
        buf = io.BytesIO()
        im.save(buf, format="PNG")
    a4_w, a4_h = (841.89, 595.27) if (w_px / h_px >= 1.15) else (595.27, 841.89)
    margin = 22.677  # 8mm
    page = raw_pdf.new_page(width=a4_w, height=a4_h)
    box = pymupdf.Rect(margin, margin, a4_w - margin, a4_h - margin)
    page.insert_image(box, stream=buf.getvalue(), keep_proportion=True)


def _append_placeholder_page(raw_pdf, evidence_name):
    import pymupdf

    page = raw_pdf.new_page(width=595.27, height=841.89)
    font_path = r"C:\Windows\Fonts\simfang.ttf"
    if not os.path.exists(font_path):
        font_path = r"C:\Windows\Fonts\simsun.ttc"
    font = pymupdf.Font(fontfile=font_path)
    text = f"此页应当为：{evidence_name}"
    fs = 18.0
    max_w = page.rect.width - 72.0
    while font.text_length(text, fontsize=fs) > max_w and fs > 10.0:
        fs -= 0.5
    tw = font.text_length(text, fontsize=fs)
    x = (page.rect.width - tw) / 2.0
    y = page.rect.height / 2.0 + fs / 2.0
    writer = pymupdf.TextWriter(page.rect)
    writer.append(pymupdf.Point(x, y), text, font=font, fontsize=fs)
    writer.write_text(page)


def _inject_wps_native_page_numbers(in_pdf_path, out_pdf_path, bookmarks):
    import pypdf
    from pypdf.generic import (
        ArrayObject,
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
        NumberObject,
        TextStringObject,
    )

    writer = pypdf.PdfWriter()

    # 1. 标准单字节 TrueType 字体 (WinAnsiEncoding 彻底杜绝双字节错位乱码)
    fd = DictionaryObject()
    fd[NameObject("/Type")] = NameObject("/FontDescriptor")
    fd[NameObject("/FontName")] = NameObject("/SimSun")
    fd[NameObject("/Flags")] = NumberObject(32)
    fd[NameObject("/ItalicAngle")] = NumberObject(0)
    fd[NameObject("/Ascent")] = NumberObject(859)
    fd[NameObject("/Descent")] = NumberObject(-140)
    fd[NameObject("/FontBBox")] = ArrayObject(
        [NumberObject(-7), NumberObject(-140), NumberObject(1000), NumberObject(859)]
    )
    fd[NameObject("/CapHeight")] = NumberObject(683)
    fd[NameObject("/StemV")] = NumberObject(0)
    fd_ref = writer._add_object(fd)

    fnt = DictionaryObject()
    fnt[NameObject("/Type")] = NameObject("/Font")
    fnt[NameObject("/Subtype")] = NameObject("/TrueType")
    fnt[NameObject("/BaseFont")] = NameObject("/SimSun")
    fnt[NameObject("/Encoding")] = NameObject("/WinAnsiEncoding")
    fnt[NameObject("/FirstChar")] = NumberObject(32)
    fnt[NameObject("/LastChar")] = NumberObject(255)
    fnt[NameObject("/Widths")] = ArrayObject([NumberObject(500)] * 224)
    fnt[NameObject("/FontDescriptor")] = fd_ref
    font_ref = writer._add_object(fnt)

    # 2. 注册 OCG 图层 (Headers/Footers)
    ocg_obj = DictionaryObject()
    ocg_obj[NameObject("/Type")] = NameObject("/OCG")
    ocg_obj[NameObject("/Name")] = TextStringObject("Headers/Footers")
    ocg_obj[NameObject("/Usage")] = DictionaryObject(
        {
            NameObject("/PageElement"): DictionaryObject(
                {NameObject("/PageElement"): DictionaryObject({NameObject("/Subtype"): NameObject("/HF")})}
            )
        }
    )
    oc_md = DictionaryObject(
        {NameObject("/Type"): NameObject("/OCMD"), NameObject("/OCGs"): writer._add_object(ocg_obj)}
    )
    oc_md_ref = writer._add_object(oc_md)

    # 3. HeaderFooterSettings XML (WPS 原生识别)
    doc_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8" ?>'
        '<HeaderFooterSettings version = "8.0">'
        '<Font name="FangSong" type="Type0" size="18"/>'
        '<Color r="0" g="0" b="0"/>'
        '<Margin top="36" left="28.3465" right="28.3465" bottom="56.6929"/>'
        '<Appearance shrink="0" fixedprint="0"/>'
        '<PageRange end="-1" start="-1" even="1" odd="1" />'
        '<Page offset="1"><PageIndex format="1"/></Page>'
        '<Date><Month format="1" />/<Day format="1" /><Year format="0" /></Date>'
        "<Header><Left></Left><Center></Center><Right></Right></Header>"
        '<Footer><Left></Left><Center></Center><Right><Page offset="1"><PageIndex format="1"/></Page></Right></Footer>'
        "</HeaderFooterSettings>"
    )
    doc_settings_stream = DecodedStreamObject()
    doc_settings_stream.set_data(doc_settings_xml.encode("utf-8"))
    doc_settings_ref = writer._add_object(doc_settings_stream)

    now_pdf = datetime.now().strftime("D:%Y%m%d%H%M%S+08'00'")
    adbe_dict = DictionaryObject(
        {
            NameObject("/LastModified"): TextStringObject(now_pdf),
            NameObject("/Private"): NameObject("/Header"),
            NameObject("/DocSettings"): doc_settings_ref,
        }
    )
    piece_info_ref = writer._add_object(DictionaryObject({NameObject("/ADBE_CompoundType"): adbe_dict}))

    wps_icv = DictionaryObject(
        {
            NameObject("/LastModified"): TextStringObject(now_pdf),
            NameObject("/DocICV"): DictionaryObject(
                {
                    NameObject("/ICV"): TextStringObject("40830DC16C094BABB5C9A81F7BBE55B2_12"),
                    NameObject("/TYPE"): TextStringObject("TEXT"),
                }
            ),
        }
    )
    writer.root_object[NameObject("/PieceInfo")] = DictionaryObject(
        {NameObject("/WPS_ICV"): writer._add_object(wps_icv)}
    )

    # 4. 先完整加载全部页面，避免对象流引用覆盖
    reader = pypdf.PdfReader(in_pdf_path)
    for page in reader.pages:
        writer.add_page(page)

    total_pages = len(writer.pages)

    # 5. 逐页注入右下角 18pt 纯阿拉伯数字 Form XObject 与 /Artifact 标记
    for idx in range(total_pages):
        page = writer.pages[idx]
        w = float(page.mediabox.width)
        page_str = str(idx + 1)
        text_width = len(page_str) * 9.0
        x = w - 28.3465 - text_width
        y = 38.692913  # 约 1.36cm

        form_xobj = DecodedStreamObject()
        form_xobj[NameObject("/Type")] = NameObject("/XObject")
        form_xobj[NameObject("/Subtype")] = NameObject("/Form")
        form_xobj[NameObject("/BBox")] = ArrayObject(
            [NumberObject(0), NumberObject(-4.5), NumberObject(text_width), NumberObject(22.5)]
        )
        form_xobj[NameObject("/Matrix")] = ArrayObject(
            [NumberObject(1), NumberObject(0), NumberObject(0), NumberObject(1), NumberObject(0), NumberObject(0)]
        )
        form_xobj[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/KSPF1"): font_ref})}
        )
        form_xobj[NameObject("/OC")] = oc_md_ref
        form_xobj[NameObject("/PieceInfo")] = piece_info_ref
        form_xobj.set_data(
            f"q\nBT\n/KSPF1 18.00 Tf\n1 0 0 1 0 0  Tm\n0 0 0 rg\n[({page_str})] TJ\nET\nQ\n".encode("latin1")
        )
        form_ref = writer._add_object(form_xobj)

        xobj_name = f"/KSPX{idx + 13}"
        if "/Resources" not in page:
            page[NameObject("/Resources")] = DictionaryObject()
        if "/XObject" not in page["/Resources"]:
            page["/Resources"][NameObject("/XObject")] = DictionaryObject()
        page["/Resources"]["/XObject"][NameObject(xobj_name)] = form_ref

        artifact_cmd = (
            f"\n/Artifact <</Contents({page_str})/Subtype/Header/Type/Pagination>>BDC\n"
            f"q\n1 0 0 1 {x:.6f} {y:.6f} cm\n{xobj_name} Do\nQ\nEMC\n"
        )
        existing = page.get_contents()
        existing_data = existing.get_data() if existing is not None else b""
        new_stream = DecodedStreamObject()
        new_stream.set_data(existing_data + artifact_cmd.encode("latin1"))
        page[NameObject("/Contents")] = writer._add_object(new_stream)

    for title, start_page in bookmarks:
        writer.add_outline_item(title, start_page - 1)

    os.makedirs(os.path.dirname(os.path.abspath(out_pdf_path)), exist_ok=True)
    with open(out_pdf_path, "wb") as f_out:
        writer.write(f_out)
    return total_pages


def _apply_paragraph_layout_options(p):
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls, qn

    p.paragraph_format.widow_control = False
    pPr = p._p.get_or_add_pPr()
    word_wrap = pPr.find(qn("w:wordWrap"))
    if word_wrap is None:
        word_wrap = parse_xml(f'<w:wordWrap {nsdecls("w")} w:val="0"/>')
        pPr.insert_element_before(word_wrap, "w:spacing", "w:ind", "w:jc", "w:rPr", "w:sectPr")
    else:
        word_wrap.set(qn("w:val"), "0")


def _enable_underline_trailing_spaces(doc):
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls, qn

    settings = doc.settings.element
    compat = settings.find(qn("w:compat"))
    if compat is None:
        compat = parse_xml(f'<w:compat {nsdecls("w")}/>')
        settings.append(compat)
    if compat.find(qn("w:ulTrailSpace")) is None:
        compat.append(parse_xml(f'<w:ulTrailSpace {nsdecls("w")}/>'))


def _format_run(run, font_name="仿宋", size_pt=14, bold=False):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt

    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for attr in ("w:eastAsia", "w:ascii", "w:hAnsi", "w:cs"):
        rFonts.set(qn(attr), font_name)


def _generate_evidence_docx(out_path, title_text, signer, evidence_data):
    import docx
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls
    from docx.shared import Cm, Pt

    doc = docx.Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.18)
    section.right_margin = Cm(3.18)
    _enable_underline_trailing_spaces(doc)

    # 1. 页脚：仿宋小四号 (sz=24)，居中 1/2
    footer = section.footer
    footer.is_linked_to_previous = False
    old_p = footer.paragraphs[0]
    old_p._p.getparent().remove(old_p._p)
    footer_xml = (
        r'''
    <w:p %s>
      <w:pPr>
        <w:pStyle w:val="Footer"/>
        <w:widowControl w:val="0"/>
        <w:wordWrap w:val="0"/>
        <w:jc w:val="center"/>
        <w:rPr>
          <w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/>
          <w:sz w:val="24"/><w:szCs w:val="24"/>
        </w:rPr>
      </w:pPr>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>1</w:t></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>/</w:t></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>1</w:t></w:r>
      <w:r><w:rPr><w:rFonts w:ascii="仿宋" w:eastAsia="仿宋" w:hAnsi="仿宋" w:cs="仿宋"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>
    </w:p>
    '''
        % nsdecls("w")
    )
    footer._element.append(parse_xml(footer_xml))

    # 2. 独立大标题：仿宋小二 (18pt)，加粗居中，段后 12pt
    title_p = doc.add_paragraph()
    _apply_paragraph_layout_options(title_p)
    title_p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(12)
    _format_run(title_p.add_run(title_text), "仿宋", 18, True)

    # 3. 标准 4 列表格 (1.4 / 3.8 / 7.8 / 1.6 cm)
    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            r'''
        <w:tblBorders %s>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>
        </w:tblBorders>
    '''
            % nsdecls("w")
        )
    )
    tblPr.append(
        parse_xml(
            r'''
        <w:tblCellMar %s>
            <w:top w:w="120" w:type="dxa"/><w:left w:w="160" w:type="dxa"/>
            <w:bottom w:w="120" w:type="dxa"/><w:right w:w="160" w:type="dxa"/>
        </w:tblCellMar>
    '''
            % nsdecls("w")
        )
    )

    col_widths = [Cm(1.4), Cm(3.8), Cm(7.8), Cm(1.6)]
    headers = ["序号", "证据名称", "证明目的", "页码"]
    h_row = table.rows[0]
    h_row._tr.get_or_add_trPr().append(parse_xml(r"<w:tblHeader %s/>" % nsdecls("w")))
    h_row._tr.get_or_add_trPr().append(parse_xml(r"<w:cantSplit %s/>" % nsdecls("w")))
    for i, h in enumerate(headers):
        cell = h_row.cells[i]
        cell.width = col_widths[i]
        cell._tc.get_or_add_tcPr().append(parse_xml(r'<w:vAlign %s w:val="center"/>' % nsdecls("w")))
        p = cell.paragraphs[0]
        _apply_paragraph_layout_options(p)
        p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        _format_run(p.add_run(h), "仿宋", 14, True)

    alignments = [
        WD_PARAGRAPH_ALIGNMENT.CENTER,
        WD_PARAGRAPH_ALIGNMENT.LEFT,
        WD_PARAGRAPH_ALIGNMENT.JUSTIFY,
        WD_PARAGRAPH_ALIGNMENT.CENTER,
    ]
    for item in evidence_data:
        row = table.add_row()
        row._tr.get_or_add_trPr().append(parse_xml(r"<w:cantSplit %s/>" % nsdecls("w")))
        vals = [item["num"], item["name"], item["goals"], item["page"]]
        for c_idx in range(4):
            cell = row.cells[c_idx]
            cell.width = col_widths[c_idx]
            cell._tc.get_or_add_tcPr().append(parse_xml(r'<w:vAlign %s w:val="center"/>' % nsdecls("w")))
            val = vals[c_idx]
            paras = val if isinstance(val, list) else [val]
            for p_idx, text in enumerate(paras):
                p = cell.paragraphs[0] if p_idx == 0 else cell.add_paragraph()
                _apply_paragraph_layout_options(p)
                p.alignment = alignments[c_idx]
                p.paragraph_format.first_line_indent = Pt(0)
                p.paragraph_format.left_indent = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                _format_run(p.add_run(str(text)), "仿宋", 14, False)

    # 4. 表格下方落款（与 FormatToLegalDocx.java 同源）
    sp_blank = doc.add_paragraph()
    _apply_paragraph_layout_options(sp_blank)
    sp_blank.paragraph_format.space_before = Pt(12)
    sp_blank.paragraph_format.space_after = Pt(0)

    sig_p = doc.add_paragraph()
    _apply_paragraph_layout_options(sig_p)
    sig_p.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
    sig_p.paragraph_format.first_line_indent = Pt(0)
    sig_p.paragraph_format.right_indent = Pt(0)
    sig_p.paragraph_format.space_before = Pt(0)
    sig_p.paragraph_format.space_after = Pt(0)
    sig_p.paragraph_format.line_spacing = Pt(25)
    _format_run(sig_p.add_run(f"{signer}：" + "\u00a0" * 20), "仿宋", 14, False)

    date_p = doc.add_paragraph()
    _apply_paragraph_layout_options(date_p)
    date_p.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
    date_p.paragraph_format.first_line_indent = Pt(0)
    date_p.paragraph_format.right_indent = Pt(0)
    date_p.paragraph_format.space_before = Pt(0)
    date_p.paragraph_format.space_after = Pt(0)
    date_p.paragraph_format.line_spacing = Pt(25)
    _format_run(date_p.add_run("年" + "\u00a0" * 5 + "月" + "\u00a0" * 5 + "日"), "仿宋", 14, False)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    doc.save(out_path)


def build_evidence_package(manifest_path):
    """读取 manifest JSON，一步生成证据材料 PDF（WPS原生页码）及标准 Word 证据目录。"""
    import pymupdf

    with open(manifest_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    items = cfg.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("manifest.items 必须为非空数组")

    pdf_output = cfg.get("pdf_output")
    docx_output = cfg.get("docx_output")
    if not pdf_output:
        raise ValueError("manifest.pdf_output 不能为空")

    title_text = cfg.get("title") or "证据目录"
    signer = (cfg.get("signer") or "提交人").rstrip("：:")

    raw_pdf = pymupdf.open()
    bookmarks = []
    ranges = []
    normalized_pages = []
    rotated_pages = []
    evidence_rows = []

    for idx, item in enumerate(items, 1):
        name = item["name"].strip()
        goals = item.get("goals") or []
        if isinstance(goals, str):
            goals = [goals]
        bookmark_title = item.get("bookmark") or f"证据{idx}：{name}"
        start_page = len(raw_pdf) + 1
        bookmarks.append((bookmark_title, start_page))

        if item.get("placeholder"):
            _append_placeholder_page(raw_pdf, name)
        else:
            files = item.get("files") or []
            if not files:
                raise ValueError(f"证据{idx}（{name}）缺少 files 列表，若为缺件请设 placeholder: true")
            for entry in files:
                if isinstance(entry, str):
                    fpath, page_spec, rot_map, img_rot = entry, None, {}, 0
                elif isinstance(entry, dict):
                    fpath = entry["path"]
                    page_spec = entry.get("pages")
                    rot_map = {int(k): int(v) for k, v in (entry.get("rotate_pages") or {}).items()}
                    img_rot = int(entry.get("rotate", 0))
                else:
                    raise ValueError(f"无法识别的文件项: {entry!r}")

                if not os.path.exists(fpath):
                    raise FileNotFoundError(f"证据文件不存在: {fpath}")

                ext = Path(fpath).suffix.lower()
                if ext in IMAGE_EXTS:
                    _append_image_page(raw_pdf, fpath, extra_rotate=img_rot)
                    if img_rot:
                        rotated_pages.append(len(raw_pdf))
                elif ext == ".pdf":
                    src = pymupdf.open(fpath)
                    try:
                        selected = _parse_page_spec(page_spec, len(src))
                        for pi in selected:
                            pno_1 = pi + 1
                            src_page = src[pi]
                            if pno_1 in rot_map:
                                angle = rot_map[pno_1]
                                mat = pymupdf.Matrix(2.0, 2.0).prerotate(angle)
                                pix = src_page.get_pixmap(matrix=mat)
                                pw, ph = (841.89, 595.27) if (pix.width / pix.height >= 1.15) else (595.27, 841.89)
                                newp = raw_pdf.new_page(width=pw, height=ph)
                                margin, bot = 18.0, 26.0
                                avail_w, avail_h = pw - 2 * margin, ph - margin - bot
                                scale = min(avail_w / pix.width, avail_h / pix.height)
                                dw, dh = pix.width * scale, pix.height * scale
                                x0, y0 = (pw - dw) / 2.0, margin + (avail_h - dh) / 2.0
                                newp.insert_image(pymupdf.Rect(x0, y0, x0 + dw, y0 + dh), pixmap=pix)
                                rotated_pages.append(len(raw_pdf))
                            elif src_page.rotation != 0:
                                # 固化带 /Rotate 的扫描件为 rotation=0，避免页码打歪遮挡正文
                                rect = src_page.rect
                                pix = src_page.get_pixmap(dpi=200)
                                newp = raw_pdf.new_page(width=rect.width, height=rect.height)
                                newp.insert_image(newp.rect, pixmap=pix, keep_proportion=True)
                                normalized_pages.append(len(raw_pdf))
                            else:
                                raw_pdf.insert_pdf(src, from_page=pi, to_page=pi)
                    finally:
                        src.close()
                else:
                    raise ValueError(f"不支持的文件类型（仅支持 PDF 及常见图片）: {fpath}")

        end_page = len(raw_pdf)
        page_str = str(start_page) if start_page == end_page else f"{start_page}-{end_page}"
        ranges.append({"num": str(idx), "name": name, "page": page_str})
        evidence_rows.append({"num": str(idx), "name": name, "goals": goals, "page": page_str})

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        raw_pdf.save(tmp_path, garbage=4, deflate=True)
        raw_pdf.close()
        total_pages = _inject_wps_native_page_numbers(tmp_path, pdf_output, bookmarks)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    if docx_output:
        _generate_evidence_docx(docx_output, title_text, signer, evidence_rows)

    return {
        "status": "ok",
        "pdf_output": str(pdf_output),
        "docx_output": str(docx_output) if docx_output else None,
        "total_pages": total_pages,
        "ranges": ranges,
        "normalized_pages": normalized_pages,
        "rotated_pages": rotated_pages,
    }
