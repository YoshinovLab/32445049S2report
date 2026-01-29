import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
import datetime, os
import tkinter as tk
from tkinter import messagebox



Gst.init(None)

def create_pipeline(output_file, realtime_f=False):
    if realtime_f:
        pipeline_str = (
            f"v4l2src device=/dev/video0 ! videoconvert ! video/x-raw,format=I420 ! "
            f"tee name=t "
            f"t. ! queue ! autovideosink "
            f"t. ! queue ! "
            f"x264enc tune=zerolatency bitrate=3000 speed-preset=superfast ! "
            f"mp4mux ! filesink location={output_file}"
        )
    else:
        pipeline_str = (
            f"v4l2src device=/dev/video0 ! videoconvert ! "
            f"x264enc tune=zerolatency bitrate=3000 speed-preset=superfast ! "
            f"mp4mux ! filesink location={output_file}"
        )
    return Gst.parse_launch(pipeline_str)



def start_recording(pipeline, bus, is_recording, realtime_f=False):
    if is_recording:
        return pipeline, bus, is_recording
    
    os.makedirs("output",exist_ok=True)
    pipeline = create_pipeline(
        f"output/{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_cam01_raw.mp4", realtime_f
        )
    bus = pipeline.get_bus()
    pipeline.set_state(Gst.State.PLAYING)
    is_recording = True
    return pipeline, bus, is_recording

def stop_recording(pipeline, bus, is_recording):
    if not is_recording:
        print("not recording now")
        return pipeline, bus, is_recording
    
    is_recording = False

    if not pipeline or not bus:
        print("pipeline or bus failed")
        pipeline = None
        bus = None
        return pipeline, bus, is_recording
    try:
        pipeline.send_event(Gst.Event.new_eos())  
    except Exception as e:
        print("Failed to send EOS:",e)
    

    timeout_sec = 15
    elapsed = 0

    while elapsed < timeout_sec:
        msg = bus.timed_pop_filtered(
            5 * Gst.SECOND,
            Gst.MessageType.EOS | Gst.MessageType.ERROR
        )

        if not msg:
            elapsed += 5
            continue
    
        if msg.type == Gst.MessageType.EOS:
            break
        elif msg.type == Gst.MessageType.ERROR:
            err, debug = msg.parse_error()
            print("Error:", err, debug)
            break
    else:
        print("time out")
    

    pipeline.set_state(Gst.State.NULL)
    pipeline = None
    bus = None
    print("fin")
    return pipeline, bus, is_recording


class SurveillanceApp:
    def __init__(self, master):
        self.master = master
        master.title("監視カメラ")

        self.pipeline = None
        self.bus = None
        self.is_recording = False
        self.is_preview = False

        self.record_btn = tk.Button(master, text="start recording", command=self.toggle_recording)
        self.record_btn.pack(pady=5)

        self.preview_btn = tk.Button(master, text="preview ON", command=self.toggle_preview)
        self.preview_btn.pack(pady=5)

        self.status_label = tk.Label(master, text="stop now")
        self.status_label.pack(pady=5)

    def toggle_recording(self):
        if not self.is_recording:
            self.pipeline, self.bus, self.is_recording = start_recording(
                self.pipeline, self.bus, self.is_recording, realtime_f=self.is_preview
            )
            self.record_btn.config(text="stop recording")
        else:
            self.pipeline, self.bus, self.is_recording = stop_recording(
                self.pipeline, self.bus, self.is_recording
            )
            self.record_btn.config(text="start recording")
        self.update_status()

    def toggle_preview(self):
        self.is_preview = not self.is_preview
        self.preview_btn.config(text="preview ON" if not self.is_preview else "preview OFF")
        self.update_status()

    def update_status(self):
        if self.is_recording:
            rec_status = "recording ON"
        else:
            rec_status = "recording OFF"

        if self.is_preview:
            prev_status = "preview ON" 
        else:
            prev_status = "preview OFF"

        self.status_label.config(text=f"status: {rec_status}, {prev_status}")


if __name__ == "__main__":
    root = tk.Tk()
    app = SurveillanceApp(root)
    root.mainloop()