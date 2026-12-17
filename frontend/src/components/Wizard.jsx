import { useEffect } from "react";

import { isVisible } from "../visibility.js";
import Field from "./Field.jsx";
import Results from "./Results.jsx";

export default function Wizard({ config, step, setStep, answers, setAnswers }) {
  const total = config.steps.length;

  // Scroll to the top whenever the step changes
  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [step]);

  if (step >= total) {
    return (
      <Results
        answers={answers}
        onEdit={() => setStep(total - 1)}
        onReset={() => {
          setAnswers({});
          setStep(0);
        }}
      />
    );
  }

  const current = config.steps[step];
  const visibleFields = current.fields.filter((name) => isVisible(config.fields[name], answers));

  function setAnswer(name, value) {
    setAnswers((prev) => {
      const next = { ...prev };
      if (value === undefined) delete next[name];
      else next[name] = value;

      // Drop answers to questions that are no longer shown. Fields are defined in
      // dependency order, so one pass is enough (marital status -> has children -> children).
      for (const [fieldName, field] of Object.entries(config.fields)) {
        if (fieldName in next && !isVisible(field, next)) delete next[fieldName];
      }
      return next;
    });
  }

  function handleSubmit(event) {
    event.preventDefault();
    setStep(step + 1);
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="eyebrow">
        {String(step + 1).padStart(2, "0")} / {current.title}
      </div>
      <h1 className="title">{current.title}</h1>
      <p className="sub">{current.subtitle} All questions are optional.</p>

      <div className="box">
        <div className="fields">
          {visibleFields.map((name) => (
            <Field
              key={name}
              name={name}
              field={config.fields[name]}
              value={answers[name]}
              onChange={(value) => setAnswer(name, value)}
            />
          ))}
        </div>
      </div>

      <div className="nav">
        {step > 0 ? (
          <button type="button" className="ghost" onClick={() => setStep(step - 1)}>
            Back
          </button>
        ) : (
          <span />
        )}
        <button type="submit" className="primary">
          {step === total - 1 ? "Show my schemes" : "Continue"}
        </button>
      </div>
    </form>
  );
}