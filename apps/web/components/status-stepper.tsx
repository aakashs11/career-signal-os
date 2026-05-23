interface StepDefinition {
  key: string;
  label: string;
  description: string;
}

interface StatusStepperProps {
  steps: StepDefinition[];
  currentStep: string;
  progressPercent: number;
  status?: string;
}

function getStepState(
  steps: StepDefinition[],
  currentStep: string,
  status: string | undefined,
  stepKey: string
): "completed" | "current" | "pending" {
  if (status === "completed") {
    return "completed";
  }

  const currentIndex = steps.findIndex((step) => step.key === currentStep);
  const stepIndex = steps.findIndex((step) => step.key === stepKey);

  if (currentStep === stepKey) {
    return "current";
  }

  if (currentIndex >= 0 && stepIndex < currentIndex) {
    return "completed";
  }

  if (status === "failed" && currentIndex >= 0 && stepIndex <= currentIndex) {
    return stepIndex === currentIndex ? "current" : "completed";
  }

  return "pending";
}

export function StatusStepper({
  steps,
  currentStep,
  progressPercent,
  status
}: StatusStepperProps) {
  return (
    <div className="status-stepper" aria-label="Workflow progress">
      <div className="progress-meta">
        <span>System status</span>
        <span>{Math.round(progressPercent)}%</span>
      </div>
      <progress value={progressPercent} max={100} aria-valuenow={progressPercent} />
      <div className="step-grid">
        {steps.map((step) => {
          const state = getStepState(steps, currentStep, status, step.key);
          return (
            <div key={step.key} className={`step-card ${state}`}>
              <div className="step-index" aria-hidden="true" />
              <div>
                <strong>{step.label}</strong>
                <p>{step.description}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
