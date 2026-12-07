/**
 * AI Response Analyzer frontend logic:
 * - Character counters and client-side validation
 * - Fictional sample loader and clear controls
 * - Duplicate-submit prevention with loading indicator
 * - Safe DOM rendering (textContent only; never innerHTML for untrusted text)
 */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const config = window.ANALYZER_CONFIG || {};
    const form = document.getElementById("analyzer-form");
    const promptInput = document.getElementById("original-prompt");
    const responseInput = document.getElementById("ai-response");
    const promptCounter = document.getElementById("prompt-char-count");
    const responseCounter = document.getElementById("response-char-count");
    const sampleBtn = document.getElementById("load-sample-btn");
    const clearBtn = document.getElementById("clear-analyzer-btn");
    const submitBtn = document.getElementById("analyze-submit-btn");
    const loadingBox = document.getElementById("analyzer-loading");
    const errorBox = document.getElementById("analyzer-error");
    const resultsSection = document.getElementById("analyzer-results");

    if (!form || !responseInput) {
      return;
    }

    let isSubmitting = false;

    function updateCounts() {
      if (promptCounter && promptInput) {
        promptCounter.textContent = `${promptInput.value.length} / ${config.maxPromptChars || 1000}`;
      }
      if (responseCounter) {
        responseCounter.textContent = `${responseInput.value.length} / ${config.maxChars || 5000}`;
      }
    }

    function showError(message) {
      errorBox.textContent = message;
      errorBox.classList.remove("hidden");
    }

    function clearError() {
      errorBox.textContent = "";
      errorBox.classList.add("hidden");
    }

    function setLoading(active) {
      isSubmitting = active;
      submitBtn.disabled = active;
      submitBtn.textContent = active ? "Analyzing..." : "Analyze Response";
      loadingBox.classList.toggle("hidden", !active);
    }

    function renderStringList(ulElement, items, emptyMessage) {
      ulElement.textContent = "";
      if (!Array.isArray(items) || items.length === 0) {
        const li = document.createElement("li");
        li.className = "muted-text";
        li.textContent = emptyMessage;
        ulElement.appendChild(li);
        return;
      }
      items.forEach(function (item) {
        const li = document.createElement("li");
        li.style.marginBottom = "0.45rem";
        li.textContent = String(item);
        ulElement.appendChild(li);
      });
    }

    function renderHighlightedComparison(container, originalText, claims) {
      container.textContent = "";
      const uniqueClaims = Array.from(new Set(claims.filter(Boolean)));
      if (uniqueClaims.length === 0) {
        container.textContent = originalText;
        return;
      }

      // Build safe text/mark segments without innerHTML
      let segments = [{ text: originalText, highlighted: false }];
      uniqueClaims.forEach(function (claim) {
        const nextSegments = [];
        segments.forEach(function (seg) {
          if (seg.highlighted) {
            nextSegments.push(seg);
            return;
          }
          const idx = seg.text.indexOf(claim);
          if (idx === -1) {
            nextSegments.push(seg);
            return;
          }
          if (idx > 0) {
            nextSegments.push({ text: seg.text.slice(0, idx), highlighted: false });
          }
          nextSegments.push({ text: claim, highlighted: true });
          const afterIdx = idx + claim.length;
          if (afterIdx < seg.text.length) {
            nextSegments.push({ text: seg.text.slice(afterIdx), highlighted: false });
          }
        });
        segments = nextSegments;
      });

      segments.forEach(function (seg) {
        if (seg.highlighted) {
          const mark = document.createElement("mark");
          mark.className = "highlight-mark";
          mark.textContent = seg.text;
          container.appendChild(mark);
        } else {
          container.appendChild(document.createTextNode(seg.text));
        }
      });
    }

    function renderAnalysisResults(payload) {
      const analysis = payload.analysis || {};
      const assessment = analysis.overall_assessment || "Needs verification";
      const badge = document.getElementById("result-assessment-badge");
      const modeBadge = document.getElementById("result-mode-badge");
      const heuristicBadge = document.getElementById("result-heuristic-badge");
      const detailLink = document.getElementById("result-detail-link");

      badge.textContent = assessment;
      badge.className = "badge";
      if (assessment === "No obvious issues detected") {
        badge.classList.add("badge-success");
      } else if (assessment === "Some claims require verification") {
        badge.classList.add("badge-warning");
      } else {
        badge.classList.add("badge-danger");
      }

      const mode = payload.analysis_mode === "live" ? "Live Gemini Analysis" : "Demo Mode (Sample Heuristic)";
      modeBadge.textContent = mode;
      modeBadge.className = "badge " + (payload.analysis_mode === "live" ? "badge-info" : "badge-warning");

      const issueCount = payload.issues_count || 0;
      heuristicBadge.textContent = `${issueCount} flagged item(s) for review`;

      if (payload.detail_url) {
        detailLink.href = payload.detail_url;
        detailLink.classList.remove("hidden");
      } else {
        detailLink.classList.add("hidden");
      }

      document.getElementById("result-summary").textContent = analysis.summary || "";
      document.getElementById("result-warning-banner").textContent = analysis.general_warning || "";

      const claimsContainer = document.getElementById("result-claims-list");
      claimsContainer.textContent = "";
      const issues = Array.isArray(analysis.potential_issues) ? analysis.potential_issues : [];

      if (issues.length === 0) {
        const emptyMsg = document.createElement("p");
        emptyMsg.className = "muted-text small-text";
        emptyMsg.textContent = "No individual claim issues were listed, though human verification is still advised.";
        claimsContainer.appendChild(emptyMsg);
      } else {
        issues.forEach(function (issue) {
          const card = document.createElement("article");
          card.className = "claim-card";

          const header = document.createElement("div");
          header.className = "btn-row";
          header.style.marginBottom = "0.45rem";

          const typeBadge = document.createElement("span");
          typeBadge.className = "badge badge-purple";
          typeBadge.textContent = issue.issue_type || "Needs Verification";

          const uncertaintyBadge = document.createElement("span");
          uncertaintyBadge.className = "badge badge-warning";
          uncertaintyBadge.textContent = issue.uncertainty || "Unverified";

          header.appendChild(typeBadge);
          header.appendChild(uncertaintyBadge);

          const quote = document.createElement("p");
          quote.className = "claim-quote";
          quote.textContent = `"${issue.claim || ""}"`;

          const explanation = document.createElement("p");
          explanation.className = "small-text";
          explanation.style.margin = "0 0 0.45rem";
          explanation.textContent = issue.explanation || "";

          const verify = document.createElement("p");
          verify.className = "small-text muted-text";
          verify.style.margin = "0";
          const strong = document.createElement("strong");
          strong.textContent = "How to verify: ";
          verify.appendChild(strong);
          verify.appendChild(document.createTextNode(issue.verification_method || ""));

          card.appendChild(header);
          card.appendChild(quote);
          card.appendChild(explanation);
          card.appendChild(verify);
          claimsContainer.appendChild(card);
        });
      }

      renderStringList(
        document.getElementById("result-unsupported-list"),
        analysis.unsupported_claims,
        "None specifically separated."
      );
      renderStringList(
        document.getElementById("result-verify-list"),
        analysis.statements_to_verify,
        "No additional statements listed."
      );
      renderStringList(
        document.getElementById("result-context-list"),
        analysis.missing_context,
        "No missing context notes highlighted."
      );
      renderStringList(
        document.getElementById("result-steps-list"),
        analysis.suggested_verification_steps,
        "Cross-check key facts with independent primary sources."
      );

      const originalText = responseInput.value.trim();
      document.getElementById("compare-original").textContent = originalText;
      const claimStrings = issues.map(function (item) {
        return item.claim;
      });
      renderHighlightedComparison(
        document.getElementById("compare-highlighted"),
        originalText,
        claimStrings
      );

      resultsSection.classList.remove("hidden");
      resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    promptInput.addEventListener("input", updateCounts);
    responseInput.addEventListener("input", updateCounts);

    sampleBtn.addEventListener("click", function () {
      clearError();
      promptInput.value = config.samplePrompt || "";
      responseInput.value = config.sampleResponse || "";
      updateCounts();
    });

    clearBtn.addEventListener("click", function () {
      clearError();
      promptInput.value = "";
      responseInput.value = "";
      resultsSection.classList.add("hidden");
      updateCounts();
      responseInput.focus();
    });

    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      if (isSubmitting) {
        return;
      }
      clearError();

      const promptVal = promptInput.value.trim();
      const responseVal = responseInput.value.trim();
      const minChars = config.minChars || 20;
      const maxChars = config.maxChars || 5000;
      const maxPrompt = config.maxPromptChars || 1000;

      if (responseVal.length < minChars) {
        showError(`Please enter an AI response of at least ${minChars} characters.`);
        responseInput.focus();
        return;
      }
      if (responseVal.length > maxChars) {
        showError(`AI response must be ${maxChars} characters or fewer.`);
        responseInput.focus();
        return;
      }
      if (promptVal.length > maxPrompt) {
        showError(`Original prompt must be ${maxPrompt} characters or fewer.`);
        promptInput.focus();
        return;
      }

      setLoading(true);
      try {
        const res = await fetch("/api/analyze", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": window.TrustCheck.getCsrfToken(),
          },
          body: JSON.stringify({
            original_prompt: promptVal,
            ai_response: responseVal,
          }),
        });

        const data = await res.json().catch(function () {
          return {};
        });

        if (!res.ok) {
          showError(data.error || "Unable to complete analysis. Please try again.");
          return;
        }

        renderAnalysisResults(data);
      } catch (err) {
        showError("Network error while contacting the analyzer. Please check your connection and try again.");
      } finally {
        setLoading(false);
      }
    });

    updateCounts();
  });
})();
