
document.addEventListener("DOMContentLoaded", function () {

    // Get all saved flashcards from HTML
    const data = document.querySelectorAll(".card-data");

    const cards = Array.from(data).map(card => ({
        question: card.dataset.question,
        answer: card.dataset.answer
    }));

    if (cards.length === 0) return;

    let currentIndex = 0;
    let reviewedCards = new Set();

    const flashcard = document.getElementById("flashcard");
    const question = document.getElementById("card-question");
    const answer = document.getElementById("card-answer");

    const counter = document.getElementById("card-counter");
    const reviewCounter = document.getElementById("review-counter");

    // Display current flashcard
    function displayCard() {

        question.textContent = cards[currentIndex].question;
        answer.textContent = cards[currentIndex].answer;

        counter.textContent =
            `Card ${currentIndex + 1} of ${cards.length}`;

        reviewCounter.textContent =
            `Reviewed: ${reviewedCards.size}`;

        flashcard.classList.remove("flipped");
    }

    // Flip flashcard
    function flipCard() {
        flashcard.classList.toggle("flipped");
    }

    flashcard.addEventListener("click", flipCard);

    document.getElementById("flip-card")
        .addEventListener("click", flipCard);

    // Previous flashcard
    document.getElementById("prev-card")
        .addEventListener("click", function () {

            currentIndex =
                (currentIndex - 1 + cards.length) % cards.length;

            displayCard();
        });

    // Next flashcard
    document.getElementById("next-card")
        .addEventListener("click", function () {

            currentIndex =
                (currentIndex + 1) % cards.length;

            displayCard();
        });

    // Mark flashcard as known
    document.getElementById("known-card")
        .addEventListener("click", function () {

            reviewedCards.add(currentIndex);

            currentIndex = (currentIndex + 1) % cards.length;

            displayCard();
        });

    // Show the first card
    displayCard();

});
