import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "termux"))
import debate_studio

def test_debate_studio_basics():
    assert len(debate_studio.DEBATE_THEMES) == 120
    assert len(debate_studio.ENGINES) == 10
    img = debate_studio.render_debate_frame(
        debate_studio.get_debate_theme("midnight_studio_01"),
        "a", "Aarav", "Priya", "Kya AI 2027 mein sabse bada shift hai?", "split_versus", 0.5
    )
    assert img.size == (720, 1280)
    print("OK: test_debate_studio passed!")

if __name__ == "__main__":
    test_debate_studio_basics()
