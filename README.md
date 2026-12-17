# RoadWatch: AI-Assisted Road Defect Detection and Maintenance Prioritization

**RoadWatch** is an AI-assisted road inspection and maintenance management prototype designed to help identify, document, assess, and prioritize visible road defects, particularly potholes.

The platform combines computer vision-based defect detection with location-based reporting, maintenance prioritization, authority review, and repair tracking. Its goal is to transform individual road damage reports into structured information that can support more organized and informed road maintenance decisions.


## 1. Problem Statement

Damaged roads and potholes create difficulties for commuters, damage vehicles, disrupt transportation, and may increase road safety risks.

However, identifying road damage is only one part of the problem. Road maintenance also involves documenting defects, assessing their urgency, prioritizing repairs, recording maintenance activities, and monitoring road conditions after repairs.

When these activities are handled through disconnected reporting and inspection processes, maintaining a consistent record of road conditions and repair history can become challenging.

RoadWatch explores how AI-assisted visual inspection and a centralized digital workflow could support these activities.

## 2. Project Objectives

- Identify visible road defects using computer vision.
- Support digital reporting with location information and visual evidence.
- Assess reported defects using a structured maintenance triage approach.
- Help organize maintenance reports according to their urgency.
- Provide an authority-side workflow for field measurements and repair records.
- Maintain inspection and repair histories.
- Introduce a provisional post-repair follow-up mechanism.

## 3. Key Features

### AI-Assisted Road Defect Detection
- Upload road images and videos for inspection.
- Detect visible potholes and supported road defects using an object detection model.
- Generate annotated detection results for visual inspection.
- Display detection confidence information.

### Location-Based Reporting
- Associate reports with geographical location information.
- Store inspection details and field observations.
- Maintain a structured record of reported road defects.

### Maintenance Prioritization
- Generate a maintenance triage index using recorded inspection factors.
- Consider available information such as defect evidence, road type, traffic exposure, water exposure, and field measurements.
- Classify reported defects into maintenance priority categories.

### Authority Review and Repair Management
- Support authority-side inspection review.
- Record field measurements and repair information.
- Update repair status and last-repaired information.
- Maintain inspection and maintenance records.

### Post-Repair Follow-up Forecast
- Provide a provisional follow-up or re-repair review window after repair completion.
- Consider recorded repair methods and available road-condition factors.
- Display a confidence indication and limitations.

**Note:** The current follow-up forecast is rule-based. It is not a machine-learning prediction trained on historical road deterioration or repair outcome data. Its output is intended as a preliminary monitoring aid, not a guaranteed pavement lifespan or failure prediction.

## 4. System Workflow

The RoadWatch workflow follows these stages:

1. **Report Submission:** A user submits a road image or video along with available location information and field observations.
2. **Defect Detection:** The computer vision model processes the submitted visual evidence and identifies supported road defects.
3. **Inspection Assessment:** The system generates annotated results and calculates a maintenance triage index using available inspection information.
4. **Authority Review:** An authority-side reviewer can examine the report, add field measurements, and record repair-related information.
5. **Repair Tracking:** The inspection record is updated as maintenance activities are completed.
6. **Post-Repair Follow-up:** The system provides a provisional review window to support subsequent monitoring.

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Flask | Web application framework |
| YOLO | Object detection |
| OpenCV | Image and video processing |
| SQLite | Database and record management |
| HTML, CSS, JavaScript | User interface |
| Pandas / NumPy | Data processing and calculations |


## 6. AI Model and Detection

RoadWatch uses a YOLO-based object detection model to identify visible road defects from submitted images and videos.

The model is intended to support visual inspection by locating potential defects and producing annotated evidence.

Detection confidence represents the model's confidence in its detection output. It should not be interpreted as a measure of actual road damage severity or engineering certainty.

If the configured model is unavailable, the application may use an alternative OpenCV-based screening mechanism where supported. Such results should not be treated as equivalent to trained-model detections.

## 7. Maintenance Triage Approach

RoadWatch uses a transparent, rule-based maintenance triage index to organize reported defects.

The assessment considers available inspection information, including:

- Detected defect evidence
- Visual defect coverage
- Road type
- Traffic exposure
- Water exposure
- Field-measured defect depth, when available

The resulting score supports maintenance prioritization within the prototype.

**Important:** The triage index is not an accident probability, certified engineering assessment, or substitute for professional road inspection.

## 8. Limitations

RoadWatch is an academic prototype and has not been validated as a production-grade road engineering or government maintenance system.

Current limitations include:

- Detection performance depends on image quality, lighting, camera angle, and model capability.
- Visual images alone cannot reliably establish true pothole depth or subsurface pavement conditions.
- Detection confidence does not guarantee that a detected defect has been correctly classified.
- The maintenance triage index is a prototype assessment mechanism and requires further field validation.
- The post-repair follow-up forecast uses predefined rules rather than historical repair outcome data.
- The system does not guarantee repair completion times, accident predictions, or pavement service life.

Professional field measurements and engineering inspections remain necessary for actual maintenance decisions.

## 9. Future Improvements

Potential future development includes:

- Training and validating detection models using a larger, locally representative road defect dataset.
- Improving defect classification and measurement accuracy.
- Integrating verified historical road maintenance and repair records.
- Developing data-driven post-repair deterioration forecasting.
- Improving geographical visualization and road-condition monitoring.
- Conducting field testing with relevant road maintenance stakeholders.

## 10. Project Significance

RoadWatch explores how artificial intelligence and digital reporting can support a more structured approach to road inspection and maintenance management.

By connecting visual defect detection, location-based reporting, maintenance prioritization, authority review, and repair follow-up, the project aims to help turn isolated road damage reports into organized maintenance information.

## 11. Project Information

**Project Name:** RoadWatch

**Category:** Artificial Intelligence / Computer Vision / Civic Technology

**Project Type:** Academic Prototype

**Primary Focus:** AI-assisted road defect detection and maintenance prioritization

**Developed for:** National Project Showcase Competition 2027

---

*RoadWatch is a prototype developed for educational and demonstration purposes. Its outputs should be reviewed and validated before being used in real-world engineering or maintenance decisions.*
