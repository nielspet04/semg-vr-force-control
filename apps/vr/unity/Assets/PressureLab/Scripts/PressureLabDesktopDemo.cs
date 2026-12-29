using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

[DisallowMultipleComponent]
public sealed class PressureLabDesktopDemo : MonoBehaviour
{
    private enum Phase
    {
        BoothReady,
        CalibrationHold,
        CalibrationRelease,
        BoothComplete,
        LabReady,
        ValveHold,
        LabComplete
    }

    private static readonly float[] CalibrationTargets = { 0.25f, 0.45f, 0.65f };
    private const float CalibrationSeconds = 1.5f;
    private const float ReleaseSeconds = 0.75f;
    private const float ValveSeconds = 3f;
    private const float ValveTarget = 0.40f;
    private const float Tolerance = 0.05f;
    private const float ReleaseThreshold = 0.05f;
    private const float ForcePerSecond = 0.33f;

    [Header("Room views")]
    [SerializeField] private GameObject boothCamera;
    [SerializeField] private GameObject labCamera;
    [SerializeField] private Transform handwheel;
    [SerializeField] private MeshRenderer passageLight;
    [SerializeField] private Material standbyLight;
    [SerializeField] private Material readyLight;
    [SerializeField] private Image pressureStatus;

    [Header("Desktop controls")]
    [SerializeField] private Button primaryButton;
    [SerializeField] private Button restartButton;
    [SerializeField] private Text primaryLabel;
    [SerializeField] private Text desktopReadout;

    [Header("Calibration console")]
    [SerializeField] private Text boothStatus;
    [SerializeField] private Text boothDetail;
    [SerializeField] private Text boothTargetValue;
    [SerializeField] private Text boothForceValue;
    [SerializeField] private RectTransform boothTargetBand;
    [SerializeField] private RectTransform boothForceBar;
    [SerializeField] private RectTransform boothHoldBar;

    [Header("Valve gauge")]
    [SerializeField] private Text labTargetValue;
    [SerializeField] private Text labForceValue;
    [SerializeField] private Text labStatus;
    [SerializeField] private RectTransform labForceMarker;
    [SerializeField] private RectTransform labHoldBar;

    private InputAction forceAxis;
    private InputAction restartAction;
    private Phase phase;
    private int calibrationIndex;
    private float simulatedForce;
    private float heldSeconds;
    private Quaternion wheelAtRest;
    private Color pressureAtRest;

    private float CurrentCalibrationTarget => CalibrationTargets[calibrationIndex];

    private void Awake()
    {
        if (!boothCamera || !labCamera || !handwheel || !passageLight || !standbyLight || !readyLight ||
            !pressureStatus || !primaryButton || !restartButton || !primaryLabel || !desktopReadout || !boothStatus ||
            !boothDetail || !boothTargetValue || !boothForceValue || !boothTargetBand || !boothForceBar ||
            !boothHoldBar || !labTargetValue || !labForceValue || !labStatus || !labForceMarker || !labHoldBar)
        {
            Debug.LogError("Pressure Lab desktop demo is missing a scene reference.", this);
            enabled = false;
            return;
        }

        wheelAtRest = handwheel.localRotation;
        pressureAtRest = pressureStatus.color;

        forceAxis = new InputAction("Adjust simulated force", InputActionType.Value, expectedControlType: "Axis");
        forceAxis.AddCompositeBinding("1DAxis")
            .With("Negative", "<Keyboard>/downArrow")
            .With("Positive", "<Keyboard>/upArrow");
        restartAction = new InputAction("Restart demo", InputActionType.Button, "<Keyboard>/r");
    }

    private void OnEnable()
    {
        primaryButton.onClick.AddListener(Advance);
        restartButton.onClick.AddListener(Restart);
        forceAxis.Enable();
        restartAction.Enable();
    }

    private void Start()
    {
        Restart();
    }

    private void OnDisable()
    {
        if (forceAxis == null)
            return;

        primaryButton.onClick.RemoveListener(Advance);
        restartButton.onClick.RemoveListener(Restart);
        forceAxis.Disable();
        restartAction.Disable();
    }

    private void OnDestroy()
    {
        forceAxis?.Dispose();
        restartAction?.Dispose();
    }

    private void Update()
    {
        if (restartAction.WasPressedThisFrame())
        {
            Restart();
            return;
        }

        if (phase != Phase.CalibrationHold && phase != Phase.CalibrationRelease && phase != Phase.ValveHold)
            return;

        float seconds = Time.deltaTime;
        simulatedForce = Mathf.Clamp01(simulatedForce + forceAxis.ReadValue<float>() * ForcePerSecond * seconds);

        switch (phase)
        {
            case Phase.CalibrationHold:
                TickHold(CurrentCalibrationTarget, CalibrationSeconds, Phase.CalibrationRelease, seconds);
                break;
            case Phase.CalibrationRelease:
                TickRelease(seconds);
                break;
            case Phase.ValveHold:
                TickHold(ValveTarget, ValveSeconds, Phase.LabComplete, seconds);
                break;
        }

        RefreshDisplays();
    }

    private void TickHold(float target, float duration, Phase next, float seconds)
    {
        heldSeconds = IsInBand(target) ? heldSeconds + seconds : 0f;
        if (heldSeconds >= duration)
            EnterPhase(next);
    }

    private void TickRelease(float seconds)
    {
        heldSeconds = simulatedForce <= ReleaseThreshold ? heldSeconds + seconds : 0f;
        if (heldSeconds < ReleaseSeconds)
            return;

        simulatedForce = 0f;
        if (calibrationIndex == CalibrationTargets.Length - 1)
        {
            EnterPhase(Phase.BoothComplete);
            return;
        }

        calibrationIndex++;
        EnterPhase(Phase.CalibrationHold);
    }

    private void Advance()
    {
        switch (phase)
        {
            case Phase.BoothReady:
                EnterPhase(Phase.CalibrationHold);
                break;
            case Phase.BoothComplete:
                boothCamera.SetActive(false);
                labCamera.SetActive(true);
                EnterPhase(Phase.LabReady);
                break;
            case Phase.LabReady:
            case Phase.LabComplete:
                simulatedForce = 0f;
                handwheel.localRotation = wheelAtRest * Quaternion.Euler(0f, 0f, 12f);
                pressureStatus.color = pressureAtRest;
                EnterPhase(Phase.ValveHold);
                break;
        }
    }

    private void Restart()
    {
        calibrationIndex = 0;
        simulatedForce = 0f;
        handwheel.localRotation = wheelAtRest;
        pressureStatus.color = pressureAtRest;
        passageLight.sharedMaterial = standbyLight;
        labCamera.SetActive(false);
        boothCamera.SetActive(true);
        EnterPhase(Phase.BoothReady);
    }

    private void EnterPhase(Phase next)
    {
        phase = next;
        heldSeconds = 0f;

        switch (phase)
        {
            case Phase.BoothComplete:
                passageLight.sharedMaterial = readyLight;
                break;
            case Phase.LabComplete:
                handwheel.localRotation = wheelAtRest * Quaternion.Euler(0f, 0f, 30f);
                pressureStatus.color = new Color32(110, 229, 210, 255);
                break;
        }

        primaryButton.interactable = phase == Phase.BoothReady || phase == Phase.BoothComplete ||
                                     phase == Phase.LabReady || phase == Phase.LabComplete;
        restartButton.interactable = phase != Phase.BoothReady;
        primaryLabel.text = phase switch
        {
            Phase.BoothReady => "Start calibration",
            Phase.BoothComplete => "Enter main lab",
            Phase.LabReady => "Engage valve",
            Phase.ValveHold => "Valve engaged",
            Phase.LabComplete => "Try valve again",
            _ => "Calibrating"
        };

        if (primaryButton.interactable && EventSystem.current)
            EventSystem.current.SetSelectedGameObject(primaryButton.gameObject);

        RefreshDisplays();
    }

    private void RefreshDisplays()
    {
        desktopReadout.text = phase switch
        {
            Phase.CalibrationHold => $"↑ / ↓  Force {Percent(simulatedForce)}   ·   Target {Percent(CurrentCalibrationTarget)}",
            Phase.CalibrationRelease => $"↓ Release   ·   Force {Percent(simulatedForce)}",
            Phase.BoothComplete => "Calibration complete",
            Phase.ValveHold => $"↑ / ↓  Force {Percent(simulatedForce)}   ·   Target {Percent(ValveTarget)}",
            Phase.LabComplete => "Pressure stabilized",
            _ => "↑ Increase force     ↓ Decrease force"
        };

        bool calibrating = phase == Phase.CalibrationHold;
        bool releasing = phase == Phase.CalibrationRelease;
        bool calibrated = phase == Phase.BoothComplete;
        boothTargetBand.gameObject.SetActive(calibrating);
        boothTargetValue.text = calibrating ? Percent(CurrentCalibrationTarget) : "—";
        boothForceValue.text = Percent(simulatedForce);
        if (calibrating)
            SetRange(boothTargetBand, CurrentCalibrationTarget - Tolerance, CurrentCalibrationTarget + Tolerance);
        SetRange(boothForceBar, 0f, simulatedForce);

        boothStatus.text = phase switch
        {
            Phase.BoothReady => "Ready to simulate",
            Phase.CalibrationHold => $"Hold {Percent(CurrentCalibrationTarget)}  ·  Step {calibrationIndex + 1} of {CalibrationTargets.Length}",
            Phase.CalibrationRelease => "Target accepted",
            _ => "Calibration complete"
        };
        boothDetail.text = phase switch
        {
            Phase.BoothReady => "Start the three force holds.",
            Phase.CalibrationHold => HoldText(CurrentCalibrationTarget, CalibrationSeconds),
            Phase.CalibrationRelease => simulatedForce > ReleaseThreshold ? "Lower force to 5% or less." : "Rest before continuing.",
            _ => "Access cleared. Enter the main lab."
        };
        float boothProgress = calibrated ? 1f
            : calibrating ? heldSeconds / CalibrationSeconds
            : releasing ? heldSeconds / ReleaseSeconds
            : 0f;
        SetRange(boothHoldBar, 0f, boothProgress);

        labTargetValue.text = $"Target {Percent(ValveTarget)}";
        labForceValue.text = $"Force {Percent(simulatedForce)}";
        labForceMarker.anchorMin = new Vector2(simulatedForce, 0.5f);
        labForceMarker.anchorMax = labForceMarker.anchorMin;
        labForceMarker.anchoredPosition = Vector2.zero;
        labStatus.text = phase switch
        {
            Phase.ValveHold => HoldText(ValveTarget, ValveSeconds),
            Phase.LabComplete => "Pressure stabilized",
            _ => "Engage the valve to start."
        };
        SetRange(labHoldBar, 0f, phase == Phase.LabComplete ? 1f : phase == Phase.ValveHold ? heldSeconds / ValveSeconds : 0f);
    }

    private string HoldText(float target, float seconds)
    {
        if (IsInBand(target))
            return $"Hold steady   {heldSeconds:0.0} / {seconds:0.0} s";

        return simulatedForce < target ? "Increase force into the band." : "Decrease force into the band.";
    }

    private bool IsInBand(float target) => Mathf.Abs(simulatedForce - target) <= Tolerance;

    private static string Percent(float force) => $"{Mathf.RoundToInt(force * 100f)}%";

    private static void SetRange(RectTransform rect, float start, float end)
    {
        rect.anchorMin = new Vector2(start, 0f);
        rect.anchorMax = new Vector2(Mathf.Clamp01(end), 1f);
        rect.offsetMin = Vector2.zero;
        rect.offsetMax = Vector2.zero;
    }
}
