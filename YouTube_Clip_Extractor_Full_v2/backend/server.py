from flask import Flask, request, jsonify, send_file
import os, subprocess, uuid

app = Flask(__name__)
UPLOADS = 'work'
os.makedirs(UPLOADS, exist_ok=True)

PASSWORD = os.environ.get("PRIVATE_PASSWORD", "12345")

@app.route('/api/process', methods=['POST'])
def process():
    data = request.json
    if data.get("password") != PASSWORD:
        return jsonify({"error": "wrong password"}), 401

    url = data.get("youtube")
    seconds = int(data.get("seconds", 10))
    clips = int(data.get("clips", 3))
    job = str(uuid.uuid4())
    folder = f"{UPLOADS}/{job}"
    os.makedirs(folder, exist_ok=True)

    video_path = f"{folder}/video.mp4"
    subprocess.run(["yt-dlp", "-o", video_path, url], check=True)

    probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                     "format=duration", "-of",
                                     "default=noprint_wrappers=1:nokey=1", video_path])
    duration = float(probe.decode())
    step = duration / clips

    list_file = f"{folder}/list.txt"
    with open(list_file, "w") as L:
        for i in range(clips):
            start = int(i*step)
            end = start + seconds
            out = f"{folder}/clip{i}.mp4"
            subprocess.run(["ffmpeg","-y","-ss",str(start),"-to",str(end),
                            "-i",video_path,"-c","copy", out])
            L.write(f"file '{out}'\n")

    final = f"{folder}/final.mp4"
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",list_file,
                    "-c","copy",final])

    return jsonify({"reel": f"/api/download/{job}"})


@app.route("/api/download/<job>")
def download(job):
    path = f"work/{job}/final.mp4"
    return send_file(path, as_attachment=True)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3000)
