import pymupdf4llm
import pathlib
import re


def extract_and_save_text(pdf_path, output_md_path):
    md_text = pymupdf4llm.to_markdown(
        pdf_path, ignore_images=True, show_progress=True, margins=(50, 30)
    )
    pathlib.Path(output_md_path).write_bytes(md_text.encode())


def remove_asterisks_from_headings(markdown_text):
    # Pattern to match headings (#, ##, or ###) and remove * inside them
    def replacer(match):
        heading = match.group(1)
        content = match.group(2).replace("*", "")
        return f"{heading} {content}"

    pattern = re.compile(r"^(#{1,3})[ \t]+(.+)", re.MULTILINE)
    return pattern.sub(replacer, markdown_text)


def join_unfinished_nonmarkdown_lines(text):
    lines = text.split("\n")
    result = []
    i = 0

    while i < len(lines):
        current = lines[i].strip()

        # If it's the last line, just add it
        if i + 1 >= len(lines):
            result.append(current)
            break

        next_line = lines[i + 1].strip()

        # Check if current and next line are not markdown-styled
        current_is_plain = not re.match(r"^(#|[*_]{1,2})", current)
        next_is_plain = not re.match(r"^(#|[*_]{1,2})", next_line)

        # Join only if current is plain, doesn't end with '.', and next is also plain
        if current_is_plain and not current.endswith(".") and next_is_plain:
            # Merge with next line
            lines[i + 1] = current + " " + next_line
        else:
            result.append(current)

        i += 1

    return "\n".join(result)


def bold_to_h2(text):
    def convert_line(line):
        # Match only lines with pure bold like **text** or __text__
        match = re.fullmatch(r"(\*\*|__)(.+?)\1", line.strip())
        if match:
            return f"## {match.group(2).strip()}"
        return line

    lines = text.split("\n")
    return "\n".join(convert_line(line) for line in lines)


def styled_to_heading3(text):
    def transform_line(line):
        # Match *, **, ***, _, __, ___ at start of line
        match = re.match(
            r"^(?P<marker>(\*{1,3}|_{1,3}))(?P<title>.+?)\1\s*(?P<rest>.*)$",
            line.strip(),
        )
        if match:
            heading = f"### {match.group('title').strip()}"
            rest = match.group("rest").strip()
            return f"{heading}\n{rest}" if rest else heading
        return line

    lines = text.split("\n")
    return "\n".join(transform_line(line) for line in lines)


def remove_short_headings(text):
    # Match lines that start with # or ## or ###... and contain only 1–2 characters of text (after stripping)
    return re.sub(r"^(#{1,6})\s+(\S{1,2})\s*$", "", text, flags=re.MULTILINE)


def increase_heading_levels(text):
    def replacer(match):
        hashes = match.group(1)
        new_level = len(hashes) + 1
        return "#" * new_level + " "

    # Only match lines that start with 1–5 '#' characters followed by a space
    pattern = re.compile(r"^(#{1,5})\s", re.MULTILINE)
    return pattern.sub(replacer, text)


def remove_bold_from_headings(text):
    # Match markdown headings and remove ** or *** from their content
    def replacer(match):
        heading = match.group(1)
        content = match.group(2)
        # Remove bold and italic markers (** and ***)
        cleaned = re.sub(r"(\*{2,3})(.+?)\1", r"\2", content)
        return f"{heading} {cleaned}"

    # Match headings: 1–6 '#' characters followed by a space and content
    pattern = re.compile(r"^(#{1,6})\s+(.*)", re.MULTILINE)
    return pattern.sub(replacer, text)


def remove_chapter_parens(text):
    # Remove anything in () or [] that contains the word 'chapter' (case-insensitive)
    pattern = re.compile(r"[\(\[][^)\]]*chapter[^)\]]*[\)\]]", re.IGNORECASE)
    return pattern.sub("", text)


def clean_md_file(file_path):
    file = pathlib.Path(file_path)
    content = file.read_text(encoding="utf-8")

    content = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", content)
    content = re.sub(r"(https?://[^\s]+|www\.[^\s]+)", "", content)
    content = re.sub(r"[A-Za-z]+:\s*@\w+", "", content)
    content = re.sub(r"\[\d+(-\d+)?(,\s*\d+(-\d+)?)*\]", "", content)
    content = re.sub(r"Fig\.\s+\d+(\.\d+)*(,\s*_[A-Z]_)?", "", content)
    content = re.sub(r"\(\)", "", content)
    content = re.sub(r"\[,\]", "", content)
    content = remove_asterisks_from_headings(content)
    content = re.sub(r"-_\n_\n?", "", content)
    content = re.sub(r"\*\*\x07\*\*", "", content)
    content = re.sub(r"~~\*\*\x07\*\*~~", "", content)
    content = content.replace("\x07", "")
    content = content.replace("ç", "").replace("Ç", "")
    content = content.replace("****", "")

    content = content.replace("\r\n", "\n")
    content = re.sub(r"\n{2,}", "__PARA_BREAK__", content)
    content = content.replace("\n", " ")
    content = content.replace("__PARA_BREAK__", "\n\n")

    content = re.sub(r"\([^()]*\bvideo\b[^()]*\)", "", content, flags=re.IGNORECASE)
    content = re.sub(
        r"\([^()]*\bvideo\b[^()]*\)|\(\s*\)|\(\s*see\s*\)",
        "",
        content,
        flags=re.IGNORECASE,
    )
    content = re.sub(
        r"\([^()]*\bvideo\b[^()]*\)|\(\s*\)", "", content, flags=re.IGNORECASE
    )
    content = re.sub(r"_ *_", "", content)
    content = re.sub(r"\([^()]*\btable\b[^()]*\)", "", content, flags=re.IGNORECASE)
    content = re.sub(r"\bfi\b", "", content)
    content = re.sub(r"~{4}", "", content)
    content = re.sub(r"\([^()]*\bfig\b[^()]*\)", "", content, flags=re.IGNORECASE)

    content = join_unfinished_nonmarkdown_lines(content)
    content = bold_to_h2(content)
    content = styled_to_heading3(content)
    content = remove_short_headings(content)
    content = increase_heading_levels(content)
    content = remove_bold_from_headings(content)
    content = remove_chapter_parens(content)

    file.write_text(content, encoding="utf-8")


pdf_file_path = "/Users/macbookair/DentX/pdfs/endo/endodontics_principles_and_practice/text-only/12.pdf"
output_file_path = "./output/{12}.md"

extract_and_save_text(pdf_file_path, output_file_path)
clean_md_file(output_file_path)


# for i in range(22):
#     pdf_file_path = f"/Users/macbookair/DentX/pdfs/endo/endodontics_principles_and_practice/text-only/{i + 1}.pdf"
#     output_file_path = f"./output/{i + 1}.md"

#     extract_and_save_text(pdf_file_path, output_file_path)
#     clean_md_file(output_file_path)
