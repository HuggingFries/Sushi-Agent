# tts_edge.py
import os
import asyncio
import edge_tts

class TTS_Edge:
    def __init__(self, audio_dir: str = "./tts_outputs"):
        self.audio_dir = audio_dir
        os.makedirs(audio_dir, exist_ok=True)

    def speak_and_save(self, text: str, filename: str = None):
        """
        text: 待读文本
        filename: 不带后缀的文件名，保存为 mp3
        """
        asyncio.run(self._edge_tts_play(text, filename))

    async def _edge_tts_play(self, text: str, filename: str = None):
        communicate = edge_tts.Communicate(text, voice="zh-CN-KangkangNeural")
        if filename:
            mp3_path = os.path.join(self.audio_dir, filename + ".mp3")
            await communicate.save(mp3_path)
            print(f"已保存语音: {mp3_path}")
        else:
            # 实时播放：保存临时文件再调用系统播放器
            import tempfile, sys
            tmp_mp3 = os.path.join(tempfile.gettempdir(), "tmp_edge_tts.mp3")
            await communicate.save(tmp_mp3)
            if sys.platform.startswith("win"):
                os.startfile(tmp_mp3)
            else:
                os.system(f"mpg123 {tmp_mp3}")

if __name__ == "__main__":
    tts = TTS_Edge(audio_dir="./tts_outputs")
    tts.speak_and_save("这是测试语音，应该是男声中文。", filename="test_voice")