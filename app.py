from flask import Flask, render_template, request, redirect
from flask import send_file
from markupsafe import Markup
import pandas as pd
import plotly.express as px
import os
import numpy as np
import joblib

# ---------------- LOAD ML MODEL ---------------- #
model = joblib.load("models/linear_regression.pkl")
scaler = joblib.load("models/scaler.pkl")
columns = joblib.load("models/columns.pkl")

app = Flask(__name__)

DATA_FILE = "data.csv"

# Dummy login users
USERS = {
    "riya": "123",
    "mentor": "project",
    "analyst": "data123"
}

# ---------------- DOWNLOAD CSV TEMPLATE ---------------- #

@app.route("/download_template")
def download_template():
    columns = [
        "name", "gender", "study_hours_per_day", "attendance_percentage",
        "screen_time_hours", "entertainment_hours", "stress_level",
        "motivation_level", "exam_anxiety_score", "previous_gpa", "major", "exam_score"
    ]
    df_template = pd.DataFrame(columns=columns)
    temp_path = "Student_Data_Template.csv"
    df_template.to_csv(temp_path, index=False)
    return send_file(temp_path, as_attachment=True)

# ---------------- LOGIN ---------------- #

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username in USERS and USERS[username] == password:
            return redirect("/dashboard")

        else:
            return render_template("login.html", error="Invalid Login")

    return render_template("login.html")


# ---------------- DASHBOARD ---------------- #

@app.route("/dashboard")
def dashboard():

    if not os.path.exists(DATA_FILE):
        return render_template(
            "dashboard.html",
            total_students=0,
            avg_marks=0,
            avg_study_hours=0,
            avg_attendance=0
        )

    df = pd.read_csv(DATA_FILE)

    total_students = len(df)
    
    if "exam_score" in df.columns:
        avg_marks = round(df["exam_score"].mean(), 2)
    else:
        avg_marks = 0
        
    avg_study_hours = round(df["study_hours_per_day"].mean(), 2) if "study_hours_per_day" in df.columns else 0
    avg_attendance = round(df["attendance_percentage"].mean(), 2) if "attendance_percentage" in df.columns else 0

    return render_template(
        "dashboard.html",
        total_students=total_students,
        avg_marks=avg_marks,
        avg_study_hours=avg_study_hours,
        avg_attendance=avg_attendance
    )


# ---------------- DATASET UPLOAD ---------------- #

@app.route("/upload")
def upload():
    return render_template("data_input.html")

#----------------csv upload-------------------#

@app.route("/upload_csv", methods=["GET", "POST"])
def upload_csv():

    if request.method == "POST":

        file = request.files["dataset"]

        if file.filename.endswith(".csv"):
            df = pd.read_csv(file)

        elif file.filename.endswith(".xlsx"):
            df = pd.read_excel(file)

        else:
            return "Unsupported file format"
        
        df.rename(columns={
        "screen_time_hours": "screen_time",
        "exam_anxiety": "exam_anxiety_score"
    }, inplace=True)
        
        # Ensure required columns exist
        if "motivation_level" not in df.columns:
            df["motivation_level"] = 5   # default value
    
        df["source"] = "CSV"

        # ----------- NEW ADDITION (MERGE DATASET) -----------

        if os.path.exists(DATA_FILE):

            old_df = pd.read_csv(DATA_FILE)

            # Combine old + new dataset
            df = pd.concat([old_df, df], ignore_index=True)

        # ----------------------------------------------------

        # Save dataset
        df.drop_duplicates(inplace=True)
        df.to_csv(DATA_FILE, index=False)

        return redirect("/preprocessing")

    return render_template("upload_csv.html")

#---------------------------preprocessing-------------------------------

@app.route("/preprocessing", methods=["GET","POST"])
def preprocessing():

    if not os.path.exists(DATA_FILE):
        return redirect("/upload")

    df = pd.read_csv(DATA_FILE)
    
    # STANDARDIZE COLUMN NAMES
    df.rename(columns={
        "screen_time_hours": "screen_time",
        "exam_anxiety": "exam_anxiety_score"
    }, inplace=True)

    # BEFORE PREPROCESSING
    before_rows = df.shape[0]
    before_cols = df.shape[1]
    before_missing = df.isnull().sum().sum()

    # HANDLE MISSING VALUES
    df.fillna(df.mean(numeric_only=True), inplace=True)
    df.fillna("Unknown", inplace=True)

    # CLEAN DATASET
    df_clean = df

    # AFTER PREPROCESSING
    after_rows = df_clean.shape[0]
    after_cols = df_clean.shape[1]
    after_missing = df_clean.isnull().sum().sum()

    df_clean.to_csv(DATA_FILE, index=False)

    return render_template(
        "preprocessing.html",
        before_rows=before_rows,
        before_cols=before_cols,
        before_missing=before_missing,
        after_rows=after_rows,
        after_cols=after_cols,
        after_missing=after_missing
    )
# ---------------- STUDENT ENTRY PAGE ---------------- #

@app.route("/student_entry")
def student_entry():
    return render_template("student_entry.html")    

#------------------add student----------------------#
@app.route("/save_student", methods=["POST"])
def save_student():

    new_data = {
        "name": request.form["name"],
        "gender": request.form["gender"],
        "study_hours_per_day": float(request.form["study_hours_per_day"]),
        "attendance_percentage": float(request.form["attendance_percentage"]),
        "screen_time": float(request.form["screen_time"]),
        "entertainment_hours": float(request.form["entertainment_hours"]),
        "stress_level": float(request.form["stress_level"]),
        "motivation_level": float(request.form["motivation_level"]),
        "exam_anxiety_score": float(request.form["exam_anxiety_score"]),
        "major": request.form["major"],
        "exam_score": float(request.form["exam_score"]),
        "source": "Manual"
    }

    new_df = pd.DataFrame([new_data])

    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        df = pd.concat([df, new_df], ignore_index=True)
    else:
        df = new_df

    df.to_csv(DATA_FILE, index=False)

    return redirect("/dashboard")    

# ---------------- VIEW STUDENTS ---------------- #

@app.route("/view_students")
def view_students():

    if not os.path.exists(DATA_FILE):
        return render_template("view_students.html", students=[])

    df = pd.read_csv(DATA_FILE)

    students = df.to_dict(orient="records")

    return render_template("view_students.html", students=students)
#-----------------EDIT STUDENT-----------------------#
@app.route("/edit_student/<int:index>")
def edit_student(index):

    df = pd.read_csv(DATA_FILE)

    student = df.iloc[index].to_dict()

    return render_template("edit_student.html", student=student, index=index)

# ---------------- DELETE STUDENT ---------------- #

@app.route("/delete_student/<int:index>")
def delete_student(index):

    df = pd.read_csv(DATA_FILE)

    df = df.drop(index).reset_index(drop=True)

    df.to_csv(DATA_FILE, index=False)

    return redirect("/view_students?msg=deleted")

#------------------DELETE ENTIRE DATASET--------------#
@app.route("/delete_dataset")
def delete_dataset():

    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)

    return redirect("/upload")
#----------------UPDATE STUDNET--------------------#
@app.route("/update_student/<int:index>", methods=["POST"])
def update_student(index):

    df = pd.read_csv(DATA_FILE)

    df.loc[index, "name"] = request.form["name"]
    df.loc[index, "gender"] = request.form["gender"]
    df.loc[index, "study_hours_per_day"] = float(request.form["study_hours_per_day"])
    df.loc[index, "attendance_percentage"] = float(request.form["attendance_percentage"])
    df.loc[index, "screen_time"] = float(request.form["screen_time"])
    df.loc[index, "entertainment_hours"] = float(request.form["entertainment_hours"])
    df.loc[index, "stress_level"] = float(request.form["stress_level"])
    df.loc[index, "motivation_level"] = float(request.form["motivation_level"])
    df.loc[index, "exam_anxiety_score"] = float(request.form["exam_anxiety_score"])
    df.loc[index, "major"] = request.form["major"]
    df.loc[index, "exam_score"] = float(request.form["exam_score"])

    df.to_csv(DATA_FILE, index=False)

    return redirect("/view_students?msg=updated")
# ---------------- EDA VISUALIZATION ---------------- #
@app.route("/eda")
def eda():

    if not os.path.exists(DATA_FILE):
        return redirect("/upload")

    df = pd.read_csv(DATA_FILE)
    corr = df.corr(numeric_only=True)["exam_score"].sort_values(ascending=False)
    df.fillna(0, inplace=True)

    insights = []
    for feature, value in corr.items():
        if feature == "exam_score": continue
        if value > 0.5: insights.append(f"{feature.replace('_',' ').title()} strongly increases Exam Score ({value:.2f})")
        elif value > 0.2: insights.append(f"{feature.replace('_',' ').title()} moderately increases Exam Score ({value:.2f})")
        elif value < -0.5: insights.append(f"{feature.replace('_',' ').title()} strongly decreases Exam Score ({value:.2f})")
        elif value < -0.2: insights.append(f"{feature.replace('_',' ').title()} moderately decreases Exam Score ({value:.2f})")

    layout_config = dict(
        margin=dict(l=20, r=20, t=90, b=20), 
        paper_bgcolor="rgba(0,0,0,0)", 
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit, sans-serif", color="#1e293b", size=13),
        title_font=dict(size=18, color="#0f172a"),
        title_x=0.5,
        title_y=0.95,
        hoverlabel=dict(bgcolor="white", font_size=13, font_family="Outfit")
    )

    # 1. Bubble Chart (Attendance vs Score)
    if "attendance_percentage" in df.columns and "major" in df.columns:
        fig1 = px.scatter(df, x="attendance_percentage", y="exam_score", size="study_hours_per_day", color="major", hover_name="major", size_max=20, opacity=0.8, title="Performance vs Attendance Overview")
    elif "attendance_percentage" in df.columns:
        fig1 = px.scatter(df, x="attendance_percentage", y="exam_score", title="Performance vs Attendance")
    else:
        fig1 = px.histogram(df, x="exam_score", marginal="violin", title="Exam Score Distribution")
    fig1.update_layout(**layout_config)

    # 2. Average Score by Major (Bar Chart)
    import plotly.graph_objects as go
    if "major" in df.columns:
        avg_scores = df.groupby("major")["exam_score"].mean().reset_index()
        fig2 = px.bar(avg_scores, x="major", y="exam_score", color="major", title="Average Exam Score by Major", text_auto=".1f")
        fig2.update_traces(textfont_size=12, textangle=0, textposition="outside", cliponaxis=False)
        fig2.update_layout(**layout_config, showlegend=False)
    else:
        fig2 = go.Figure()
        fig2.add_annotation(text="Major column not included in dataset.", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False, font=dict(size=16, color="#64748b"))
        fig2.update_layout(**layout_config, title="Average Exam Score by Major")

    # 3. Study Hours Distribution
    if "major" in df.columns:
        fig3 = px.histogram(df, x="study_hours_per_day", color="major", nbins=30, title="Study Hours Distribution by Major", color_discrete_sequence=px.colors.qualitative.Bold)
    else:
        fig3 = px.histogram(df, x="study_hours_per_day", nbins=30, title="Study Hours Distribution", color_discrete_sequence=['#10b981'])
    fig3.update_layout(**layout_config)

    # 4. Stress Level Impact
    fig4 = px.box(df, x="stress_level", y="exam_score", color="stress_level", title="Stress Level Impact on Score", color_discrete_sequence=px.colors.qualitative.Pastel)
    fig4.update_layout(**layout_config)

    # 5. Screen Time vs Score
    if "screen_time" in df.columns:
        df["screen_rounded"] = df["screen_time"].apply(lambda x: f"{round(x)} hrs")
        fig5 = px.box(df, x="screen_rounded", y="exam_score", color="screen_rounded", title="Score Distribution across Screen Time", category_orders={"screen_rounded": [f"{i} hrs" for i in range(1, 15)]})
    else:
        fig5 = go.Figure()
        fig5.add_annotation(text="Screen Time column not included.", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False, font=dict(size=16, color="#64748b"))
        fig5.update_layout(title="Score Distribution by Screen Time")
    fig5.update_layout(**layout_config)

    # 6. Motivation level vs Score
    if "motivation_level" in df.columns:
        fig6 = px.scatter(df, x="motivation_level", y="exam_score", opacity=0.6, title="Motivation Level vs Exam Score", color_discrete_sequence=['#f59e0b'], trendline="ols", trendline_color_override="#ef4444")
    else:
        fig6 = px.histogram(df, x="exam_score", title="Exam Score Dist", color_discrete_sequence=['#f59e0b'])
    fig6.update_layout(**layout_config)

    # 7. Study vs Performance Density Map
    fig7 = px.density_heatmap(df, x="study_hours_per_day", y="exam_score", title="Study Time vs Performance Density", color_continuous_scale="Sunsetdark")
    fig7.update_layout(**layout_config)
    
    # 8. Student Distribution Pie Chart
    if "major" in df.columns:
        fig8 = px.pie(df, names="major", title="Student Distribution by Major", color_discrete_sequence=px.colors.qualitative.Set3, hole=0.3)
        pie_layout = layout_config.copy()
        pie_layout["margin"] = dict(l=20, r=20, t=100, b=20)
        fig8.update_layout(**pie_layout)
    else:
        fig8 = go.Figure()
        fig8.add_annotation(text="Major column not included in dataset.", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False, font=dict(size=16, color="#64748b"))
        fig8.update_layout(**layout_config, title="Student Distribution by Major")

    # 9. Study Hours vs Attendance
    if "study_hours_per_day" in df.columns and "attendance_percentage" in df.columns:
        fig9 = px.scatter(df, x="study_hours_per_day", y="attendance_percentage", opacity=0.6, title="Study Hours vs Attendance", color_discrete_sequence=['#14b8a6'], trendline="ols", trendline_color_override="#0f766e")
    else:
        fig9 = px.histogram(df, x="exam_score", title="Overall Performance Insights")
    fig9.update_layout(**layout_config)

    chart1 = Markup(fig1.to_html(full_html=False, config={'displayModeBar': False}))
    chart2 = Markup(fig2.to_html(full_html=False, config={'displayModeBar': False}))
    chart3 = Markup(fig3.to_html(full_html=False, config={'displayModeBar': False}))
    chart4 = Markup(fig4.to_html(full_html=False, config={'displayModeBar': False}))
    chart5 = Markup(fig5.to_html(full_html=False, config={'displayModeBar': False}))
    chart6 = Markup(fig6.to_html(full_html=False, config={'displayModeBar': False}))
    chart7 = Markup(fig7.to_html(full_html=False, config={'displayModeBar': False}))
    chart8 = Markup(fig8.to_html(full_html=False, config={'displayModeBar': False}))
    chart9 = Markup(fig9.to_html(full_html=False, config={'displayModeBar': False}))

    return render_template(
        "eda.html",
        chart1=chart1, chart2=chart2, chart3=chart3, chart4=chart4,
        chart5=chart5, chart6=chart6, chart7=chart7, chart8=chart8,
        chart9=chart9, insights=insights
    )

# ---------------- PREDICTION HOME ---------------- #

@app.route("/prediction")
def prediction():
    return render_template("prediction_home.html")


# ---------------- SINGLE PREDICTION FORM ---------------- #

@app.route("/single_prediction")
def single_prediction():
    return render_template("single_prediction.html")


# ---------------- BULK PREDICTION PAGE ---------------- #

@app.route("/bulk_prediction")
def bulk_prediction():
    return render_template("bulk_prediction.html")


# =========================================================
# SINGLE STUDENT PREDICTION
# =========================================================

@app.route("/predict_single", methods=["POST"])
def predict_single_student():

    study = float(request.form["study_hours_per_day"])
    attendance = float(request.form["attendance_percentage"])
    screen = float(request.form["screen_time"])
    entertainment = float(request.form["entertainment_hours"])
    stress = float(request.form["stress_level"])
    anxiety = float(request.form["exam_anxiety_score"])
    gpa = float(request.form["previous_gpa"])
    motivation = float(request.form["motivation_level"])
    major = request.form["major"]

    # Convert GPA scale
    if gpa > 4:
        gpa = (gpa / 10) * 4
        
    social_media = entertainment / 2
    netflix = entertainment / 2

    input_dict = {
        "study_hours_per_day": study,
        "attendance_percentage": attendance,
        "screen_time": screen,
        "stress_level": stress,
        "exam_anxiety_score": anxiety,
        "previous_gpa": gpa,
        "motivation_level": motivation,
        "major": major,
        "social_media_hours": social_media, 
        "netflix_hours": netflix,
    }

    input_df = pd.DataFrame([input_dict])

    # Encode
    input_df = pd.get_dummies(input_df)

    # Match training columns
    input_df = input_df.reindex(columns=columns, fill_value=0)

    # Scale
    scaled_data = scaler.transform(input_df)

    # Predict
    prediction = model.predict(scaled_data)

    # Convert prediction scale to exam score
    predicted_score = prediction[0] 

    # Round result
    predicted_score = round(predicted_score, 2)

    # Keep score between 0 and 100
    predicted_score = np.clip(predicted_score, 0, 100)

    # Performance level
    if predicted_score >= 80:
        performance = "Excellent"
    elif predicted_score >= 60:
        performance = "Good"
    elif predicted_score >= 40:
        performance = "Average"
    else:
        performance = "Needs Improvement"

    # Suggestions
    suggestions = []

    if study < 3:
        suggestions.append("Increase study hours to at least 4–5 hours daily.")

    if attendance < 75:
        suggestions.append("Maintain attendance above 80%.")

    if screen > 6:
        suggestions.append("Reduce screen time to improve concentration.")

    if stress > 7:
        suggestions.append("High stress detected. Practice relaxation techniques.")

    if motivation < 5:
        suggestions.append("Improve motivation using goal-based study planning.")

    if gpa < 2.5:
        suggestions.append("Focus on revision and concept clarity to improve GPA.")

    return render_template(
        "single_predict.html",
        score=predicted_score,
        performance=performance,
        suggestions=suggestions
    )


# =========================================================
# BULK DATASET PREDICTION
# =========================================================

@app.route("/bulk_predict", methods=["POST"])
def bulk_predict():
    

    file = request.files["dataset"]

    if file.filename.endswith(".csv"):
        df = pd.read_csv(file)

    elif file.filename.endswith(".xlsx"):
        df = pd.read_excel(file)

    else:
        return "Unsupported file format"

    # Create a copy for processing to avoid polluting the output
    df_process = df.copy()

    # Rename specific columns to match the training data requirements
    df_process.rename(columns={
        "screen_time_hours": "screen_time",
        "exam_anxiety": "exam_anxiety_score"
    }, inplace=True)
    
    required_columns = [
    "study_hours_per_day",
    "attendance_percentage",
    "screen_time",
    "entertainment_hours",
    "stress_level",
    "exam_anxiety_score",
    "previous_gpa",
    "motivation_level"
    ]

    for col in required_columns:
        if col not in df_process.columns:
            df_process[col] = 0
            
    # Handle missing numeric values safely
    df_process[required_columns] = df_process[required_columns].apply(pd.to_numeric, errors='coerce').fillna(0)
    
    # Remove exam_score column if present in processing
    if "exam_score" in df_process.columns:
        df_process = df_process.drop("exam_score", axis=1)

    # Merge entertainment columns if needed
    if "social_media_hours" not in df_process.columns:
        df_process["social_media_hours"] = df_process["entertainment_hours"] / 2

    if "netflix_hours" not in df_process.columns:
        df_process["netflix_hours"] = df_process["entertainment_hours"] / 2

    # GPA conversion
    if "previous_gpa" in df_process.columns:
        df_process["previous_gpa"] = df_process["previous_gpa"].apply(
            lambda x: (x/10)*4 if x > 4 else x
        )

    # Encoding
    df_encoded = pd.get_dummies(df_process)

    # Align columns
    model_input = df_encoded.reindex(columns=columns, fill_value=0)

    # Scale
    scaled_data = scaler.transform(model_input)

    # Predict
    predictions = model.predict(scaled_data)

    # Convert to exam score scale
    predicted_scores = predictions.clip(0,100)

    # Ensure output dataset has exactly one column named 'exam_score' and no previous predicted results
    if "exam_score" in df.columns:
        df = df.drop("exam_score", axis=1)
    if "predicted_exam_score" in df.columns:
        df = df.drop("predicted_exam_score", axis=1)

    df["exam_score"] = np.round(predicted_scores, 2)

    # Save output
    output_file = "predicted_results.csv"

    if os.path.exists(output_file):
        old_results = pd.read_csv(output_file)
        # Prevent column duplicated if old results had different name
        if "predicted_exam_score" in old_results.columns:
            old_results.rename(columns={"predicted_exam_score": "exam_score"}, inplace=True)
            
        combined = pd.concat([old_results, df], ignore_index=True)
        combined.drop_duplicates(inplace=True)
        combined.to_csv(output_file, index=False)
    else:
        df.to_csv(output_file, index=False)

    return render_template(
        "bulk_predict.html",
        download_ready=True
    )


# =========================================================
# DOWNLOAD RESULT
# =========================================================

@app.route("/download_result")
def download_result():

    return send_file(
        "predicted_results.csv",
        as_attachment=True
    )

# =========================================================
# CLEAR PREDICTIONS
# =========================================================

@app.route("/clear_predictions")
def clear_predictions():
    if os.path.exists("predicted_results.csv"):
        os.remove("predicted_results.csv")
    return redirect("/result?msg=deleted")

    
#----------------------RESULT-----------------------------#    
@app.route("/result")
def results():

    if not os.path.exists("predicted_results.csv"):
        return render_template("results.html", data_available=False)

    df = pd.read_csv("predicted_results.csv")

    # In case previous results had the old column name
    if "predicted_exam_score" in df.columns and "exam_score" not in df.columns:
        df.rename(columns={"predicted_exam_score": "exam_score"}, inplace=True)

    if "exam_score" not in df.columns:
        return render_template("results.html", data_available=False)

    total_predictions = len(df)
    avg_score = round(df["exam_score"].mean(), 2)

    excellent = len(df[df["exam_score"] >= 80])

    good = len(df[(df["exam_score"] >= 60) & (df["exam_score"] < 80)])

    average = len(df[(df["exam_score"] >= 40) & (df["exam_score"] < 60)])

    poor = len(df[df["exam_score"] < 40])

    fig = px.histogram(
        df,
        x="exam_score",
        nbins=30,
        title="Predicted Score Distribution",
        color_discrete_sequence=['#3b82f6']
    )

    layout_config = dict(
        margin=dict(l=20, r=20, t=80, b=20), 
        paper_bgcolor="rgba(0,0,0,0)", 
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit, sans-serif", color="#1e293b", size=13),
        title_font=dict(size=18, color="#0f172a"),
        title_x=0.5,
        title_y=0.95,
        hoverlabel=dict(bgcolor="white", font_size=13, font_family="Outfit")
    )

    fig.update_layout(**layout_config)
    chart = Markup(fig.to_html(full_html=False, config={'displayModeBar': False}))
    
    category_data = {
    "Category": ["Excellent", "Good", "Average", "Needs Improvement"],
    "Count": [excellent, good, average, poor]
}

    cat_df = pd.DataFrame(category_data)

    fig2 = px.pie(
        cat_df,
        names="Category",
        values="Count",
        title="Student Performance Distribution",
        color_discrete_sequence=px.colors.qualitative.Pastel,
        hole=0.3
    )

    fig2.update_layout(**layout_config)
    pie_chart = Markup(fig2.to_html(full_html=False, config={'displayModeBar': False}))

    return render_template(
    "results.html",
    data_available=True,
    total_predictions=total_predictions,
    avg_score=avg_score,
    excellent=excellent,
    good=good,
    average=average,
    poor=poor,
    chart=chart,
    pie_chart=pie_chart
)
    
# ---------------- RUN APP ---------------- #

if __name__ == "__main__":
    app.run(debug=True)