/**
 * Accessible interactive quiz component shared by Bias Detector and Privacy Guide.
 * Renders questions safely using DOM methods and persists completion to /api/learning-progress.
 */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const questions = Array.isArray(window.TRUSTCHECK_QUIZ_DATA) ? window.TRUSTCHECK_QUIZ_DATA : [];
    const root = document.getElementById("quiz-root");
    if (!root || questions.length === 0) {
      return;
    }

    const moduleKey = root.dataset.moduleKey || "";
    const progressEl = document.getElementById("quiz-progress-text");
    const questionEl = document.getElementById("quiz-question-text");
    const optionsEl = document.getElementById("quiz-options");
    const feedbackEl = document.getElementById("quiz-feedback");
    const retryBtn = document.getElementById("quiz-retry-btn");
    const nextBtn = document.getElementById("quiz-next-btn");
    const restartBtn = document.getElementById("quiz-restart-btn");
    const savedBadge = document.getElementById("quiz-saved-badge");

    let currentIndex = 0;
    let firstTryScore = 0;
    let hadWrongAttempt = false;
    let questionSolved = false;

    async function saveQuizProgress(score, total) {
      if (!moduleKey) {
        return;
      }
      try {
        const res = await fetch("/api/learning-progress", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": window.TrustCheck.getCsrfToken(),
          },
          body: JSON.stringify({
            module_key: moduleKey,
            completed: true,
            score: score,
            total: total,
          }),
        });
        if (res.ok && savedBadge) {
          savedBadge.textContent = `Completed (Last Score: ${score}/${total})`;
          savedBadge.className = "badge badge-success";
        }
      } catch (err) {
        // Non-blocking: quiz remains usable even if progress sync fails temporarily
      }
    }

    function renderQuestion() {
      const q = questions[currentIndex];
      hadWrongAttempt = false;
      questionSolved = false;

      progressEl.textContent = `Question ${currentIndex + 1} of ${questions.length}`;
      questionEl.textContent = q.scenario || q.question || "";
      optionsEl.textContent = "";

      feedbackEl.className = "alert hidden";
      feedbackEl.textContent = "";
      retryBtn.classList.add("hidden");
      nextBtn.classList.add("hidden");
      restartBtn.classList.add("hidden");

      q.options.forEach(function (optionText, idx) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "quiz-option";
        btn.textContent = optionText;
        btn.addEventListener("click", function () {
          handleAnswer(btn, idx, q);
        });
        optionsEl.appendChild(btn);
      });
    }

    function handleAnswer(selectedBtn, selectedIdx, q) {
      if (questionSolved) {
        return;
      }
      const optionButtons = optionsEl.querySelectorAll(".quiz-option");
      optionButtons.forEach(function (btn) {
        btn.classList.remove("correct", "incorrect");
      });

      if (selectedIdx === q.correct_index) {
        questionSolved = true;
        if (!hadWrongAttempt) {
          firstTryScore += 1;
        }
        selectedBtn.classList.add("correct");
        optionButtons.forEach(function (btn) {
          btn.disabled = true;
        });

        feedbackEl.className = "alert alert-success";
        feedbackEl.textContent = `Correct! ${q.explanation}`;
        retryBtn.classList.add("hidden");

        if (currentIndex < questions.length - 1) {
          nextBtn.textContent = "Next Question";
          nextBtn.classList.remove("hidden");
          nextBtn.focus();
        } else {
          nextBtn.textContent = "Finish Quiz";
          nextBtn.classList.remove("hidden");
          nextBtn.focus();
        }
      } else {
        hadWrongAttempt = true;
        selectedBtn.classList.add("incorrect");
        feedbackEl.className = "alert alert-warning";
        feedbackEl.textContent = "Not quite. Look closely at what assumption or risk is present and try again.";
        retryBtn.classList.remove("hidden");
      }
    }

    function showSummary() {
      progressEl.textContent = "Quiz Completed";
      questionEl.textContent = `You answered ${firstTryScore} out of ${questions.length} question(s) correctly on your first try.`;
      optionsEl.textContent = "";
      feedbackEl.className = "alert alert-success";
      feedbackEl.textContent = "Great work building critical AI awareness. Your completion has been recorded.";
      retryBtn.classList.add("hidden");
      nextBtn.classList.add("hidden");
      restartBtn.classList.remove("hidden");
      saveQuizProgress(firstTryScore, questions.length);
    }

    retryBtn.addEventListener("click", function () {
      const optionButtons = optionsEl.querySelectorAll(".quiz-option");
      optionButtons.forEach(function (btn) {
        btn.classList.remove("incorrect");
        btn.disabled = false;
      });
      feedbackEl.className = "alert hidden";
      retryBtn.classList.add("hidden");
      if (optionButtons[0]) {
        optionButtons[0].focus();
      }
    });

    nextBtn.addEventListener("click", function () {
      if (currentIndex < questions.length - 1) {
        currentIndex += 1;
        renderQuestion();
      } else {
        showSummary();
      }
    });

    restartBtn.addEventListener("click", function () {
      currentIndex = 0;
      firstTryScore = 0;
      renderQuestion();
    });

    renderQuestion();
  });
})();
