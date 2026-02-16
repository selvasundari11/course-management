from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import razorpay
from .models import Course, Enrollment, Module, Payment, Review


def home(request):
    featured_courses = Course.objects.filter(is_published=True)[:6]
    return render(request, 'courses/home.html', {'courses': featured_courses})


def course_list(request):
    courses = Course.objects.filter(is_published=True)
    return render(request, 'courses/course_list.html', {'courses': courses})

def course_detail(request, slug):
    course = get_object_or_404(Course, slug=slug, is_published=True)
    is_enrolled = False
    progress = 0
    
    if request.user.is_authenticated:
        try:
            enrollment = Enrollment.objects.get(user=request.user, course=course)
            is_enrolled = True
            progress = enrollment.progress
        except Enrollment.DoesNotExist:
            pass
    
    return render(request, 'courses/course_detail.html', {
        'course': course,
        'is_enrolled': is_enrolled,
        'progress': progress
    })

@login_required
def dashboard(request):
    enrollments = Enrollment.objects.filter(user=request.user).select_related('course')
    return render(request, 'courses/dashboard.html', {'enrollments': enrollments})

@login_required
def enroll_course(request, slug):
    course = get_object_or_404(Course, slug=slug)
    
    if course.price > 0:
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        order = client.order.create({
            'amount': int(course.price * 100),
            'currency': 'INR',
            'receipt': f'course_{course.id}_{request.user.id}'
        })
        return render(request, 'courses/payment.html', {
            'course': course,
            'order_id': order['id'],
            'amount': course.price
        })
    
    # Free course
    enrollment, created = Enrollment.objects.get_or_create(
        user=request.user, 
        course=course,
        defaults={'progress': 0.0}
    )
    if created:
        messages.success(request, f'Enrolled in "{course.title}"!')
    return redirect('courses:dashboard')

@csrf_exempt
@login_required
def verify_payment(request):
    if request.method == 'POST':
        try:
            course_id = int(request.POST.get('course_id'))
            course = get_object_or_404(Course, id=course_id)
            
            # ✅ TEST PAYMENT - Always succeeds for testing
            enrollment, created = Enrollment.objects.get_or_create(
                user=request.user, 
                course=course, 
                defaults={'progress': 0.0}
            )
            
            if created:
                # Create test payment record
                Payment.objects.create(
                    enrollment=enrollment,
                    razorpay_order_id=request.POST.get('razorpay_order_id', 'test_order'),
                    razorpay_payment_id=request.POST.get('razorpay_payment_id', 'test_payment'),
                    amount=course.price,
                    status='paid'
                )
                messages.success(request, f'🎉 Enrolled in "{course.title}" successfully!')
            else:
                messages.info(request, f'Already enrolled in "{course.title}"!')
            
            return redirect('courses:dashboard')
            
        except Exception as e:
            messages.error(request, 'Payment processing failed. Please try again.')
    
    return redirect('courses:course_list')


# @csrf_exempt
# @login_required
# def verify_payment(request):
#     if request.method == 'POST':
#         try:
#             razorpay_payment_id = request.POST.get('razorpay_payment_id')
#             razorpay_order_id = request.POST.get('razorpay_order_id')
#             course_id = int(request.POST.get('course_id'))
            
#             course = get_object_or_404(Course, id=course_id)
#             client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
#             payment = client.payment.fetch(razorpay_payment_id)
            
#             if payment.get('status') == 'captured':
#                 enrollment, created = Enrollment.objects.get_or_create(
#                     user=request.user, course=course, defaults={'progress': 0.0}
#                 )
#                 Payment.objects.create(
#                     enrollment=enrollment,
#                     razorpay_order_id=razorpay_order_id,
#                     razorpay_payment_id=razorpay_payment_id,
#                     amount=course.price,
#                     status='paid'
#                 )
#                 messages.success(request, f'Enrolled in "{course.title}"!')
#                 return redirect('courses:dashboard')
#         except Exception:
#             messages.error(request, 'Payment failed!')
    
#     return redirect('courses:course_list')

# @login_required
# def module_detail(request, course_slug, module_id):
#     course = get_object_or_404(Course, slug=course_slug)
#     enrollment = get_object_or_404(Enrollment, user=request.user, course=course)
#     module = get_object_or_404(Module, id=module_id, course=course)
#     return render(request, 'courses/module_detail.html', {
#         'course': course,
#         'module': module,
#         'enrollment': enrollment
#     })
# @login_required
# def module_detail(request, course_slug, module_id):
#     course = get_object_or_404(Course, slug=course_slug)
#     module = get_object_or_404(Module, id=module_id, course=course)
    
#     # ✅ CHECK ENROLLMENT WITHOUT CRASHING
#     is_enrolled = Enrollment.objects.filter(
#         user=request.user, 
#         course=course
#     ).exists()
    
#     context = {
#         'course': course,
#         'module': module,
#         'is_enrolled': is_enrolled
#     }
    
#     # ✅ PASS VIDEO URL - YOUR FIELD: video_file
#     if is_enrolled and module.video_file:
#         context['video_url'] = module.video_file.url
    
#     return render(request, 'courses/module_detail.html', context)

@login_required
def module_detail(request, course_slug, module_id):
    # 1. Get the course and module
    course = get_object_or_404(Course, slug=course_slug)
    module = get_object_or_404(Module, id=module_id, course=course)
    
    # 2. Check enrollment (Match what the Admin sees)
    is_enrolled = Enrollment.objects.filter(
        user=request.user, 
        course=course
    ).exists()
    
    # 3. Build the context carefully
    context = {
        'course': course,
        'module': module,
        'is_enrolled': is_enrolled, # This MUST match the template
    }
    
    # 4. Handle the video URL
    if is_enrolled and module.video_file:
        context['video_url'] = module.video_file.url
    
    return render(request, 'courses/module_detail.html', context)