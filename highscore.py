def save_highscore(score):
    # Speichert den Run-Score zeilenweise für spätere Bestwert-Ermittlung.
    try:
        with open("highscore.txt", "a", encoding="utf-8") as file:
            file.write(f"{int(score)}\n")
    except OSError:
        pass


def load_highscore():
    # Liest alle gültigen Scores und gibt den höchsten Wert zurück.
    try:
        with open("highscore.txt", "r", encoding="utf-8") as file:
            scores = []
            for line in file:
                stripped = line.strip()
                if stripped:
                    try:
                        scores.append(int(stripped))
                    except ValueError:
                        continue
            return max(scores) if scores else 0
    except OSError:
        return 0