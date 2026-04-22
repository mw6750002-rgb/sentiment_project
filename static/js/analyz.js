document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('analyze-form');
    const analyzeBtn = document.getElementById('analyze-btn');
    const resultsSection = document.getElementById('results-section');
    const resultCard = document.getElementById('result-card');

    form.addEventListener('submit', async (e) => {
        // 1. Prevent the default page reload
        e.preventDefault();

        // 2. Get the text and update UI to show "Loading"
        const textInput = document.getElementById('text-input').value;
        const originalBtnText = analyzeBtn.innerText;
        analyzeBtn.innerText = "Analyzing...";
        analyzeBtn.disabled = true;

        try {
            // 3. Send the data to our Flask API
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                    // Note: We don't need to pass the JWT token in headers manually 
                    // because we configured Flask to store it in HttpOnly cookies!
                },
                body: JSON.stringify({ text: textInput })
            });

            const data = await response.json();

            if (response.ok) {
                // 4. Update the UI with the results
                document.getElementById('res-sentiment').innerText = data.sentiment;
                document.getElementById('res-confidence').innerText = data.confidence;
                document.getElementById('res-text').innerText = data.text;

                // Change color based on sentiment
                resultCard.className = `result-card ${data.sentiment.toLowerCase()}`;

                // Unhide the results section
                resultsSection.style.display = 'block';
            } else {
                alert("Error: " + data.error);
            }

        } catch (error) {
            console.error("Analysis failed:", error);
            alert("Something went wrong. Please check your connection.");
        } finally {
            // 5. Reset the button
            analyzeBtn.innerText = originalBtnText;
            analyzeBtn.disabled = false;
        }
    });
});