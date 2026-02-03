"""
Main Window - GUI application for Git Commit Tracker.

This module provides the main application window using tkinter.
"""

import logging
import threading
from datetime import date, datetime
from pathlib import Path
from tkinter import (
    Tk, ttk, filedialog, messagebox, scrolledtext,
    StringVar, IntVar, BooleanVar, DoubleVar
    )
from typing import List, Optional, Callable

from git_commit_tracker.models import FilterConfig, StatisticsResult, StatisticsData
from git_commit_tracker.scanner import ProjectScanner
from git_commit_tracker.statistics import StatisticsEngine
from git_commit_tracker.reports import ReportGenerator
from git_commit_tracker.utils import setup_logger


logger = logging.getLogger(__name__)


class MainWindow:
    """
    Main application window for Git Commit Tracker.

    Provides a complete GUI for:
    - Adding and managing project paths
    - Setting filter criteria (users, date range)
    - Running analysis and viewing results
    - Generating reports in various formats
    """

    def __init__(self):
        """Initialize the main window."""
        self.root = Tk()
        self.root.title("Git Commit Tracker")
        self.root.geometry("900x700")

        # Core components
        self.scanner = ProjectScanner()
        self.engine = StatisticsEngine()
        self.report_generator = ReportGenerator()
        self.current_result: Optional[StatisticsResult] = None

        # GUI variables
        self.project_paths_var = StringVar()
        self.users_var = StringVar()
        self.start_date_var = StringVar()
        self.end_date_var = StringVar()
        self.progress_var = DoubleVar(value=0)
        self.status_var = StringVar(value="Ready")
        self.is_running = BooleanVar(value=False)

        # Setup logging
        setup_logger(console=True)

        # Build UI
        self._build_ui()

        logger.info("Application started")

    def _build_ui(self) -> None:
        """Build the user interface."""
        # Create notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # Project Management Tab
        project_frame = ttk.Frame(notebook)
        notebook.add(project_frame, text="Projects")
        self._build_projects_tab(project_frame)

        # Filters Tab
        filter_frame = ttk.Frame(notebook)
        notebook.add(filter_frame, text="Filters")
        self._build_filters_tab(filter_frame)

        # Results Tab
        results_frame = ttk.Frame(notebook)
        notebook.add(results_frame, text="Results")
        self._build_results_tab(results_frame)

        # Status bar
        self._build_status_bar()

    def _build_projects_tab(self, parent: ttk.Frame) -> None:
        """Build the project management tab."""
        # Main container
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        # Add project section
        add_frame = ttk.LabelFrame(container, text="Add Project Path")
        add_frame.pack(fill="x", pady=5)

        ttk.Entry(add_frame, textvariable=self.project_paths_var, width=50).pack(
            side="left", padx=5, pady=10
        )
        ttk.Button(add_frame, text="Browse", command=self._browse_project).pack(
            side="left", padx=5
        )
        ttk.Button(add_frame, text="Add", command=self._add_project).pack(
            side="left", padx=5
        )
        ttk.Button(add_frame, text="Scan Directory", command=self._scan_directory).pack(
            side="left", padx=5
        )

        # Project list
        list_frame = ttk.LabelFrame(container, text="Project Paths")
        list_frame.pack(fill="both", expand=True, pady=5)

        # Treeview for projects
        columns = ("path",)
        self.projects_tree = ttk.Treeview(list_frame, columns=columns, show="headings")
        self.projects_tree.heading("path", text="Repository Path")
        self.projects_tree.column("path", width=800)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.projects_tree.yview)
        self.projects_tree.configure(yscrollcommand=scrollbar.set)

        self.projects_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Remove button
        ttk.Button(list_frame, text="Remove Selected", command=self._remove_project).pack(
            pady=5
        )

        # Refresh list
        self._refresh_projects_list()

    def _build_filters_tab(self, parent: ttk.Frame) -> None:
        """Build the filters tab."""
        # Main container
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        # User filter
        user_frame = ttk.LabelFrame(container, text="Filter by User")
        user_frame.pack(fill="x", pady=5)

        ttk.Label(user_frame, text="Usernames (comma separated):").pack(
            anchor="w", padx=5, pady=5
        )
        ttk.Entry(user_frame, textvariable=self.users_var).pack(
            fill="x", padx=5, pady=5
        )
        ttk.Label(user_frame, text="Leave empty to include all users").pack(
            anchor="w", padx=5, pady=(0, 5)
        )

        # Date filter
        date_frame = ttk.LabelFrame(container, text="Filter by Date Range")
        date_frame.pack(fill="x", pady=5)

        date_input_frame = ttk.Frame(date_frame)
        date_input_frame.pack(fill="x", padx=5, pady=5)

        ttk.Label(date_input_frame, text="Start Date:").pack(side="left", padx=5)
        ttk.Entry(date_input_frame, textvariable=self.start_date_var, width=15).pack(
            side="left", padx=5
        )
        ttk.Label(date_input_frame, text="(YYYY-MM-DD, leave empty for no limit)").pack(
            side="left", padx=5
        )

        ttk.Label(date_input_frame, text="End Date:").pack(side="left", padx=(20, 5))
        ttk.Entry(date_input_frame, textvariable=self.end_date_var, width=15).pack(
            side="left", padx=5
        )
        ttk.Label(date_input_frame, text="(YYYY-MM-DD, leave empty for no limit)").pack(
            side="left", padx=5
        )

        # Quick date buttons
        button_frame = ttk.Frame(date_frame)
        button_frame.pack(fill="x", padx=5, pady=5)

        ttk.Button(button_frame, text="Last 7 Days", command=lambda: self._set_date_range(7)).pack(
            side="left", padx=5
        )
        ttk.Button(button_frame, text="Last 30 Days", command=lambda: self._set_date_range(30)).pack(
            side="left", padx=5
        )
        ttk.Button(button_frame, text="This Year", command=self._set_this_year).pack(
            side="left", padx=5
        )
        ttk.Button(button_frame, text="Clear Dates", command=self._clear_dates).pack(
            side="left", padx=5
        )

        # Analyze button
        analyze_frame = ttk.Frame(container)
        analyze_frame.pack(fill="x", pady=20)

        self.analyze_btn = ttk.Button(
            analyze_frame,
            text="▶ Start Analysis",
            command=self._start_analysis
        )
        self.analyze_btn.pack(pady=10)

        # Progress bar
        self.progress_bar = ttk.Progressbar(
            container,
            variable=self.progress_var,
            maximum=100
        )
        self.progress_bar.pack(fill="x", padx=5, pady=5)

    def _build_results_tab(self, parent: ttk.Frame) -> None:
        """Build the results tab."""
        # Main container
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        # Summary section
        summary_frame = ttk.LabelFrame(container, text="Summary")
        summary_frame.pack(fill="x", pady=5)

        self.summary_text = scrolledtext.ScrolledText(
            summary_frame,
            height=8,
            wrap="word"
        )
        self.summary_text.pack(fill="both", expand=True, padx=5, pady=5)

        # Report generation section
        report_frame = ttk.LabelFrame(container, text="Generate Report")
        report_frame.pack(fill="x", pady=5)

        report_button_frame = ttk.Frame(report_frame)
        report_button_frame.pack(fill="x", padx=5, pady=5)

        ttk.Button(report_button_frame, text="HTML Report", command=lambda: self._generate_report("html")).pack(
            side="left", padx=5
        )
        ttk.Button(report_button_frame, text="PDF Report", command=lambda: self._generate_report("pdf")).pack(
            side="left", padx=5
        )
        ttk.Button(report_button_frame, text="Excel Report", command=lambda: self._generate_report("excel")).pack(
            side="left", padx=5
        )

        # Detailed results
        details_frame = ttk.LabelFrame(container, text="Detailed Results")
        details_frame.pack(fill="both", expand=True, pady=5)

        # Create treeview for commits
        columns = ("date", "author", "message", "files", "added", "deleted")
        self.commits_tree = ttk.Treeview(details_frame, columns=columns, show="headings")

        self.commits_tree.heading("date", text="Date")
        self.commits_tree.heading("author", text="Author")
        self.commits_tree.heading("message", text="Message")
        self.commits_tree.heading("files", text="Files")
        self.commits_tree.heading("added", text="+")
        self.commits_tree.heading("deleted", text="-")

        self.commits_tree.column("date", width=130)
        self.commits_tree.column("author", width=150)
        self.commits_tree.column("message", width=400)
        self.commits_tree.column("files", width=60)
        self.commits_tree.column("added", width=60)
        self.commits_tree.column("deleted", width=60)

        scrollbar = ttk.Scrollbar(details_frame, orient="vertical", command=self.commits_tree.yview)
        self.commits_tree.configure(yscrollcommand=scrollbar.set)

        self.commits_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _build_status_bar(self) -> None:
        """Build the status bar."""
        status_bar = ttk.Frame(self.root)
        status_bar.pack(side="bottom", fill="x")

        ttk.Label(status_bar, textvariable=self.status_var).pack(side="left", padx=5, pady=5)

    def _browse_project(self) -> None:
        """Browse for a project directory."""
        path = filedialog.askdirectory(title="Select Git Repository")
        if path:
            self.project_paths_var.set(path)

    def _add_project(self) -> None:
        """Add a project path to the list."""
        path = self.project_paths_var.get().strip()
        if not path:
            messagebox.showwarning("Warning", "Please enter a path")
            return

        try:
            if self.scanner.add_project_path(path):
                self._refresh_projects_list()
                self.project_paths_var.set("")
                self.status_var.set(f"Added: {path}")
            else:
                messagebox.showinfo("Info", "Path already exists in the list")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add path:\n{e}")

    def _remove_project(self) -> None:
        """Remove selected project from the list."""
        selection = self.projects_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a project to remove")
            return

        for item in selection:
            path = self.projects_tree.item(item)["values"][0]
            self.scanner.remove_project_path(path)

        self._refresh_projects_list()
        self.status_var.set("Project(s) removed")

    def _refresh_projects_list(self) -> None:
        """Refresh the projects list display."""
        # Clear existing items
        for item in self.projects_tree.get_children():
            self.projects_tree.delete(item)

        # Add projects
        for path in self.scanner.get_project_paths():
            self.projects_tree.insert("", "end", values=(path,))

    def _scan_directory(self) -> None:
        """Scan a directory for Git repositories."""
        path = filedialog.askdirectory(title="Select Directory to Scan")
        if not path:
            return

        try:
            repos = self.scanner.scan_directory(path)

            if repos:
                for repo in repos:
                    self.scanner.add_project_path(repo)
                self._refresh_projects_list()
                self.status_var.set(f"Found {len(repos)} repositories")
                messagebox.showinfo("Scan Complete", f"Found {len(repos)} Git repositories")
            else:
                messagebox.showinfo("Scan Complete", "No Git repositories found")
        except Exception as e:
            messagebox.showerror("Error", f"Scan failed:\n{e}")

    def _set_date_range(self, days: int) -> None:
        """Set date range for last N days."""
        end = date.today()
        start = date.fromordinal(end.toordinal() - days)
        self.start_date_var.set(start.strftime("%Y-%m-%d"))
        self.end_date_var.set(end.strftime("%Y-%m-%d"))

    def _set_this_year(self) -> None:
        """Set date range to current year."""
        today = date.today()
        start = date(today.year, 1, 1)
        end = date(today.year, 12, 31)
        self.start_date_var.set(start.strftime("%Y-%m-%d"))
        self.end_date_var.set(end.strftime("%Y-%m-%d"))

    def _clear_dates(self) -> None:
        """Clear date filters."""
        self.start_date_var.set("")
        self.end_date_var.set("")

    def _start_analysis(self) -> None:
        """Start the analysis in a background thread."""
        if self.is_running.get():
            messagebox.showinfo("Info", "Analysis is already running")
            return

        # Get project paths
        paths = self.scanner.get_project_paths()
        if not paths:
            messagebox.showwarning("Warning", "Please add at least one project path")
            return

        # Parse filters
        try:
            filters = self._parse_filters()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return

        # Disable analyze button
        self.is_running.set(True)
        self.analyze_btn.config(state="disabled")
        self.progress_var.set(0)
        self.status_var.set("Starting analysis...")

        # Run analysis in background thread
        thread = threading.Thread(target=self._run_analysis, args=(paths, filters))
        thread.daemon = True
        thread.start()

    def _parse_filters(self) -> FilterConfig:
        """Parse filter inputs into a FilterConfig."""
        # Parse users
        users_str = self.users_var.get().strip()
        users = [u.strip() for u in users_str.split(",")] if users_str else []

        # Parse dates
        start_str = self.start_date_var.get().strip()
        end_str = self.end_date_var.get().strip()

        start_date = None
        end_date = None

        if start_str:
            try:
                start_date = datetime.strptime(start_str, "%Y-%m-%d").date()
            except ValueError:
                raise ValueError(f"Invalid start date format: {start_str}")

        if end_str:
            try:
                end_date = datetime.strptime(end_str, "%Y-%m-%d").date()
            except ValueError:
                raise ValueError(f"Invalid end date format: {end_str}")

        return FilterConfig(
            users=users,
            start_date=start_date,
            end_date=end_date,
            repositories=self.scanner.get_project_paths()
        )

    def _run_analysis(self, paths: List[str], filters: FilterConfig) -> None:
        """Run the analysis (called in background thread)."""
        try:
            self.status_var.set("Analyzing repositories...")
            self.progress_var.set(10)

            # Run analysis
            result = self.engine.analyze_repositories(paths, filters)
            self.current_result = result
            self.progress_var.set(90)

            if result.success:
                self.status_var.set("Analysis complete")
                self.progress_var.set(100)
                # Update UI in main thread
                self.root.after(0, self._display_results)
            else:
                self.status_var.set("Analysis completed with errors")
                self.root.after(0, lambda: self._show_errors(result.errors))

        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            self.status_var.set("Analysis failed")
            self.root.after(0, lambda: messagebox.showerror("Error", f"Analysis failed:\n{e}"))
        finally:
            self.is_running.set(False)
            self.root.after(0, lambda: self.analyze_btn.config(state="normal"))

    def _display_results(self) -> None:
        """Display analysis results."""
        if not self.current_result or not self.current_result.data:
            return

        data = self.current_result.data

        # Update summary
        summary = f"""Total Commits: {data.total_commits}
Files Changed: {data.total_files_changed}
Lines Added: {data.total_lines_added}
Lines Deleted: {data.total_lines_deleted}
Net Changes: {data.get_net_lines_changed():+d}
Average per Commit: {data.get_average_lines_per_commit():.1f}
Date Range: {data.get_date_range_string()}
Repositories: {len(data.repository_distribution)}
Contributors: {len(data.user_contributions)}
Processing Time: {self.current_result.processing_time:.2f} seconds"""

        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", summary)

        # Update commits tree
        for item in self.commits_tree.get_children():
            self.commits_tree.delete(item)

        for commit in data.commits:
            self.commits_tree.insert("", "end", values=(
                commit.commit_date.strftime("%Y-%m-%d %H:%M"),
                commit.author_name,
                commit.message[:50] + "..." if len(commit.message) > 50 else commit.message,
                commit.stats.files_changed,
                f"+{commit.stats.lines_added}",
                f"-{commit.stats.lines_deleted}"
            ))

    def _show_errors(self, errors: List[str]) -> None:
        """Show error messages."""
        if errors:
            messagebox.showwarning("Warnings", "\n".join(errors))

    def _generate_report(self, format_type: str) -> None:
        """Generate a report in the specified format."""
        if not self.current_result or not self.current_result.data:
            messagebox.showwarning("Warning", "No analysis results to report")
            return

        # Get output path
        default_name = f"git_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format_type}"
        path = filedialog.asksaveasfilename(
            defaultextension=f".{format_type}",
            initialfile=default_name,
            filetypes=[(f"{format_type.upper()} files", f"*.{format_type}"), ("All files", "*.*")]
        )

        if not path:
            return

        try:
            self.status_var.set(f"Generating {format_type.upper()} report...")

            if format_type == "html":
                self.report_generator.generate_html_report(self.current_result.data, path)
            elif format_type == "pdf":
                self.report_generator.generate_pdf_report(self.current_result.data, path)
            elif format_type == "excel":
                self.report_generator.generate_excel_report(self.current_result.data, path)

            self.status_var.set(f"Report saved: {path}")
            messagebox.showinfo("Success", f"Report generated:\n{path}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate report:\n{e}")
            self.status_var.set("Report generation failed")

    def run(self) -> None:
        """Run the application."""
        self.root.mainloop()
