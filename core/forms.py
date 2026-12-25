from django import forms
from .models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["name", "roll_no", "student_class", "phone", "address"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .classes import all_classes
        current = self.initial.get("student_class") or ""
        options = all_classes([current])
        self.fields["student_class"] = forms.ChoiceField(
            label="Student class",
            choices=[("", "-- Select class --")] + [(c, c) for c in options],
        )


from .models import Teacher


class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = ["name", "subject", "phone"]


from .models import Fee


class FeeForm(forms.ModelForm):
    class Meta:
        model = Fee
        fields = ["student", "title", "amount", "paid", "date", "remarks"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def clean(self):
        data = super().clean()
        amount = data.get("amount")
        paid = data.get("paid")
        if amount is not None and paid is not None and paid > amount:
            self.add_error("paid", "Paid amount cannot be more than the total amount.")
        return data
