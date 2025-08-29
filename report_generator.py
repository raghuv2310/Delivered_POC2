import os
import openpyxl
from datetime import datetime
from openpyxl.styles.fonts import Font
from openpyxl.styles.borders import Border, Side
from openpyxl.styles.alignment import Alignment
from PyQt5 import QtWidgets
 
class ReportGenerator:
    def __init__(self, config):
        self.config = config
 
    def generate_report(self, result,analysis_duration):
        # Ensure "Report" folder exists
        report_folder = os.path.join(os.getcwd(), "Report")
        os.makedirs(report_folder, exist_ok=True)
 
        # Generate timestamp for filename and report
        current_timestamp = datetime.now()
        report_timestamp = current_timestamp.strftime("%Y-%m-%d %H:%M:%S")
        filename_timestamp = current_timestamp.strftime("%Y%m%d_%H%M%S")
        default_filename = f"Report_{filename_timestamp}.xlsx"
        default_filepath = os.path.join(report_folder, default_filename)
 
       
        
       
        # Create a workbook and select the active worksheet
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Noise Analysis Report"
 
        # Define border style
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
 
        summary_headers = [
            "Classification Summary",
            "",
            "Total Frames Analyzed",
            "Configured Analysis Duration",
            "Report Time"
        ]
        summary_values = [
            "",
            "",
            len(result),
            f"{analysis_duration} seconds",
            report_timestamp
        ]
 
        # Add summary with borders
        for row, (header, value) in enumerate(zip(summary_headers, summary_values), start=1):
            header_cell = ws.cell(row=row, column=1, value=header)
            header_cell.font = Font(bold=True)
            header_cell.border = border
 
            value_cell = ws.cell(row=row, column=2, value=value)
            value_cell.border = border
            value_cell.alignment = Alignment(horizontal='center')
 
        # Add a blank row
        ws.cell(row=6, column=1, value="")
 
        # Add Class Distribution with borders
        ws.cell(row=7, column=1, value="Class Distribution").font = Font(bold=True)
 
        # Distribution headers with borders
        distribution_headers = ["Class", "Number of Frames"]
        for col, header in enumerate(distribution_headers, 1):
            header_cell = ws.cell(row=8, column=col, value=header)
            header_cell.font = Font(bold=True)
            header_cell.border = border
 
        # Prepare classification statistics
        all_classes = ["A", "B", "C", "D", "E", "F", "X"]
 
        class_counts = {cls: 0 for cls in all_classes}  # Initialize all classes with 0
        total_frames = 0
 
        # Count class occurrences
        for frame_num, classification in result.items():
            classval = classification[0]
            class_counts[classval] = class_counts.get(classval, 0) + 1
            total_frames += 1
 
        # Populate class distribution with borders
        for row, (cls, count) in enumerate(sorted(class_counts.items()), start=9):
            
 
            # Class column
            class_cell = ws.cell(row=row, column=1, value=f"Class {cls}")
            class_cell.border = border
 
            # Count column
            count_cell = ws.cell(row=row, column=2, value=count)
            count_cell.border = border
 
           
        # Add another blank row
        ws.cell(row=len(class_counts) + 10, column=1, value="")
 
        # Define header row for detailed classification with borders
        headers = [
            "Frame Number",
            "Class",
            "Noise Value"
        ]
 
        # Write headers with basic styling and borders
        for col, header in enumerate(headers, 1):
            header_cell = ws.cell(row=len(class_counts) + 12, column=col, value=header)
            header_cell.font = Font(bold=True)
            header_cell.border = border
 
        # Populate detailed classification data with borders
        for row, (frame_num, classification) in enumerate(sorted(result.items()), start=len(class_counts) + 13):
            classval = classification[0]
            noise_value = round(classification[1], 2)
 
            # Frame Number column
            frame_cell = ws.cell(row=row, column=1, value=frame_num)
            frame_cell.border = border
 
            # Class column
            class_cell = ws.cell(row=row, column=2, value=classval)
            class_cell.border = border
 
            # Noise Value column
            noise_cell = ws.cell(row=row, column=3, value=noise_value)
            noise_cell.border = border
 
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = adjusted_width
 
        # Save the workbook
        try:
            wb.save(default_filepath)
 
            QtWidgets.QMessageBox.information(
                None,
                "Report Generated",
                f"Excel report saved successfully at:\n{default_filepath}",
            )
 
        except PermissionError:
            QtWidgets.QMessageBox.warning(
                None,
                "Permission Denied",
                "Could not save the file. It might be open in another application.",
            )
        except Exception as e:
            QtWidgets.QMessageBox.warning(
                None,
                "Error",
                f"An error occurred while generating the report: {str(e)}",
            )