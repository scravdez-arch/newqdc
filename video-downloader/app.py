from flask import Flask, render_template, request, send_file, after_this_request
import yt_dlp
import os
import subprocess
import uuid

app = Flask(__name__)

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        url = request.form["url"]
        file_id = str(uuid.uuid4())

        raw_template = os.path.join(DOWNLOAD_DIR, f"{file_id}.%(ext)s")
        clean_file = os.path.join(DOWNLOAD_DIR, f"{file_id}_clean.mp4")

        ydl_opts = {
            "format": "bestvideo+bestaudio/best",
            "outtmpl": raw_template,
            "merge_output_format": "mp4",
            "quiet": True,
            "no_warnings": True,
            "postprocessors": [
                {
                    "key": "FFmpegMetadata",
                    "add_metadata": False
                }
            ],
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        raw_file = os.path.join(DOWNLOAD_DIR, f"{file_id}.mp4")

        subprocess.run([
            "ffmpeg", "-y",
            "-i", raw_file,
            "-map_metadata", "-1",
            "-metadata", f"title={info.get('title', 'Video')}",
            "-metadata", "comment=Downloaded locally",
            "-c", "copy",
            clean_file
        ], check=True)

        os.remove(raw_file)

        return render_template(
            "index.html",
            title=info.get("title"),
            uploader=info.get("uploader"),
            duration=info.get("duration"),
            filename=os.path.basename(clean_file)
        )

    return render_template("index.html")


@app.route("/download/<filename>")
def download(filename):
    path = os.path.join(DOWNLOAD_DIR, filename)

    @after_this_request
    def cleanup(response):
        try:
            os.remove(path)
        except Exception:
            pass
        return response

    return send_file(path, as_attachment=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=4830)
