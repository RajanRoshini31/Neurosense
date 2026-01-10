// ROSHINI : Common functions for All games

async function saveScore(gameName, score) {
    try {
        const response = await fetch('/save_score', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                game_name: gameName,
                score: score
            })
        });

        if (response.ok) {
            console.log('Score saved successfully');
        } else {
            console.error('Failed to save score');
        }
    } catch (error) {
        console.error('Error saving score:', error);
    }
}
