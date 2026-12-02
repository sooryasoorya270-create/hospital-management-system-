from django.shortcuts import render,redirect,get_object_or_404
from django.http import HttpResponse
from . models import dbt,doctor,Appointment,booking as Booking,PatientProfile
from .forms import BookingForm, contactform, PatientProfileForm 
from django.contrib.auth.forms import UserCreationForm 
from django.contrib.auth.decorators import login_required
from .recommendation import recommend_doctors, find_specializations
from django.contrib import messages
from django.utils import timezone
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.urls import reverse
from django.contrib.auth.decorators import user_passes_test



# Create your views here.

def patient_required(view_func):
    decorated_view = user_passes_test(
        lambda user: (
            user.is_authenticated
            and not user.is_staff
            and not user.is_superuser
            and not hasattr(user, 'doctor_profile')
        ),
        login_url='login'
    )(view_func)

    return decorated_view

def index(request):
    numbers={
        "num1":[1,2,3,4,5,6,7,8,9,10]
        }
    return render(request,"index.html",numbers)
def about(request):
    fruits={
        "fruits_name":["apple","banana","grapes","mango"]
    }
    return render(request,"about.html",fruits)
def doctors(request):
    data=doctor.objects.all()
    doctr_dtls={
        "doctorr":data
    }
    
    return render(request,"doctors.html",doctr_dtls)
def contact(request):
    if request.method=='POST':
        form=contactform(request.POST)
        if form.is_valid():
            form.save()
            return redirect('index')
    else:
        form=contactform()
    return render(request,"contact.html",{'form':form})

def departments(request):
    dict_dbt={
        "department":dbt.objects.all()
    }
    return render(request,"departments.html",dict_dbt)


@patient_required
@login_required
def booking(request):

    # Get selected doctor from URL
    doctor_id = request.GET.get('doctor_id')

    selected_doctor = None

    if doctor_id:
        selected_doctor = get_object_or_404(
            doctor,
            id=doctor_id
        )

    # Automatically get logged-in patient details
    patient_name = (
        request.user.get_full_name()
        or request.user.username
    )

    patient_email = request.user.email

    if request.method == 'POST':

        form = BookingForm(request.POST)

        if form.is_valid():

            appointment = form.save(commit=False)

            # Automatically save logged-in patient
            appointment.user = request.user
            appointment.patient_name = patient_name
            

            appointment.save()

            messages.success(
                request,
                'Your appointment has been booked successfully!'
            )

            return redirect('patient_dashboard')

    else:

        initial_data = {
            'patient_name': patient_name,
            'patient_email': patient_email,
        }

        if selected_doctor:
            initial_data['doctor_name'] = selected_doctor

        form = BookingForm(initial=initial_data)

    # Prevent selecting a past appointment date
    form.fields['booking_ON'].widget.attrs['min'] = (
        timezone.localdate().isoformat()
    )

    return render(
        request,
        'booking.html',
        {'form': form}
    )



class CustomSignupForm(UserCreationForm):

    first_name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter first name'
        })
    )

    last_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter last name'
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email address'
        })
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'password1',
            'password2'
        ]



def signup(request):

    if request.method == 'POST':

        form = CustomSignupForm(request.POST)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Registration successful! Please login.'
            )

            return redirect('login')

    else:
        form = CustomSignupForm()

    return render(
        request,
        'signup.html',
        {'form': form}
    )

def smart_recommendation(request):
    doctors = []
    symptoms = ""
    searched = False

    if request.method == "POST":
        symptoms = request.POST.get("symptoms", "").strip()
        searched = True

        if symptoms:
            doctors = recommend_doctors(symptoms)

    return render(
        request,
        "smart_recommendation.html",
        {
            "doctors": doctors,
            "symptoms": symptoms,
            "searched": searched,
        },
    )

@login_required
def patient_dashboard(request):

    profile, created = PatientProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST' and 'update_profile_photo' in request.POST:

        profile_form = PatientProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if profile_form.is_valid():
            profile_form.save()

            messages.success(
                request,
                'Profile photo updated successfully!'
            )

            return redirect('patient_dashboard')

        else:
            messages.error(
                request,
                'Please select a valid image.'
            )

    else:
        profile_form = PatientProfileForm(instance=profile)

    appointments = Booking.objects.filter(
        user=request.user
    ).select_related('doctor_name').order_by('-booking_ON')

    total_appointments = appointments.count()

    pending_appointments = appointments.filter(
        status='Pending'
    ).count()

    confirmed_appointments = appointments.filter(
        status='Confirmed'
    ).count()

    cancelled_appointments = appointments.filter(
        status='Cancelled'
    ).count()

    context = {
        'appointments': appointments,
        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'confirmed_appointments': confirmed_appointments,
        'cancelled_appointments': cancelled_appointments,
        'profile': profile,
        'profile_form': profile_form,
    }

    return render(request, 'patient_dashboard.html', context)


@login_required
def cancel_appointment(request, appointment_id):

    appointment = get_object_or_404(
        Booking,
        id=appointment_id,
        user=request.user
    )

    if request.method == 'POST':

        if appointment.status == 'Pending':

            appointment.status = 'Cancelled'
            appointment.save()

            messages.success(
                request,
                'Appointment cancelled successfully!'
            )

        else:
            messages.error(
                request,
                'Only pending appointments can be cancelled.'
            )

    return redirect('patient_dashboard')




@login_required
def doctor_dashboard(request):

    doctor_profile = get_object_or_404(
        doctor,
        user=request.user
    )

    appointments = Booking.objects.filter(
        doctor_name=doctor_profile
    ).order_by('-booking_ON', '-booking_time')

    context = {
        'doctor_profile': doctor_profile,
        'appointments': appointments,
        'total_appointments': appointments.count(),
        'pending_appointments': appointments.filter(
            status='Pending'
        ).count(),
        'confirmed_appointments': appointments.filter(
            status='Confirmed'
        ).count(),
        'completed_appointments': appointments.filter(
            status='Completed'
        ).count(),
        'cancelled_appointments': appointments.filter(
            status='Cancelled'
        ).count(),
    }

    return render(
        request,
        'doctor_dashboard.html',
        context
    )


@login_required
def update_doctor_appointment(request, appointment_id):

    doctor_profile = get_object_or_404(
        doctor,
        user=request.user
    )

    appointment = get_object_or_404(
        Booking,
        id=appointment_id,
        doctor_name=doctor_profile
    )

    if request.method == 'POST':

        new_status = request.POST.get('status')

        if new_status in ['Confirmed', 'Completed', 'Cancelled']:

            appointment.status = new_status
            appointment.save()

            messages.success(
                request,
                'Appointment status updated successfully!'
            )

        else:
            messages.error(
                request,
                'Invalid appointment status.'
            )

    return redirect('doctor_dashboard')



class RoleBasedLoginView(LoginView):

    def get_success_url(self):

        # Respect a valid next URL if supplied
        redirect_url = self.get_redirect_url()

        if redirect_url:
            return redirect_url

        user = self.request.user

        # Admin login
        if user.is_superuser or user.is_staff:
            return reverse('admin:index')

        # Doctor login
        if hasattr(user, 'doctor_profile'):
            return reverse('doctor_dashboard')

        # Patient login
        return reverse('patient_dashboard')

    




