"""Isolated, bounded PDF processing for an uploaded résumé."""
import io
import sys

import pikepdf


def rebuild():
    if sys.platform.startswith("linux"):
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (5, 6))
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
    with pikepdf.open(io.BytesIO(sys.stdin.buffer.read()), attempt_recovery=False) as source, pikepdf.new() as dest:
        if source.is_encrypted or not 1 <= len(source.pages) <= 30 or len(source.objects) > 25000:
            return False
        for obj in source.objects:
            if isinstance(obj, (pikepdf.Dictionary, pikepdf.Stream)):
                if obj.get("/S") in ("/JavaScript", "/Launch", "/RichMediaExecute") or obj.get("/Type") == "/EmbeddedFile":
                    return False
        dest.pages.extend(source.pages)
        for page in dest.pages:
            for key in ("/Annots", "/AA", "/Thumb", "/Metadata", "/PieceInfo", "/PresSteps", "/B"):
                if key in page.obj:
                    del page.obj[key]
        output = io.BytesIO()
        dest.save(output)
        if output.tell() > 5 * 1024**2:
            return False
        sys.stdout.buffer.write(output.getvalue())
        return True


if __name__ == "__main__":
    sys.exit(0 if rebuild() else 1)
