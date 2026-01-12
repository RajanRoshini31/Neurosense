async function saveScore(gameName, score) {
    try {
        const res = await fetch('/save_score', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                game_name: gameName,
                score: score
            })
        });

        if (!res.ok) throw new Error("Failed");

        console.log("Score saved");
    } catch (err) {
        console.error("Save error:", err);
    }
}
