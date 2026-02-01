from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages as django_messages
from django.views.decorators.csrf import csrf_exempt
from .models import Staff, OTP, Message, Reply, BossUpdate
from .utils import send_otp_sms
import json
from django.utils import timezone


def staff_login(request):
    if request.method == 'POST':
        mobile_number = request.POST.get('mobile_number')
        
        # Remove any non-digit characters
        mobile_number = ''.join(filter(str.isdigit, mobile_number))
        
        staff, created = Staff.objects.get_or_create(
            mobile_number=mobile_number,
            defaults={'name': f'Staff {mobile_number}'}
        )
        
        # Generate and save OTP
        otp_code = OTP.generate_otp()
        OTP.objects.create(staff=staff, otp_code=otp_code)
        
        # In production, uncomment to send actual SMS
        # send_otp_sms(mobile_number, otp_code)
        
        # For development, show OTP on screen
        django_messages.success(request, f'Development: Your OTP is {otp_code}')
        
        request.session['mobile_number'] = mobile_number
        request.session['otp_sent'] = True
        
        return redirect('verify_otp')
    
    return render(request, 'staff_messages/staff_login.html')

def verify_otp(request):
    if not request.session.get('otp_sent'):
        return redirect('staff_login')
    
    mobile_number = request.session.get('mobile_number')
    staff = get_object_or_404(Staff, mobile_number=mobile_number)
    
    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        
        # Get the latest OTP for this staff
        latest_otp = OTP.objects.filter(staff=staff, is_used=False).order_by('-created_at').first()
        
        if latest_otp and latest_otp.otp_code == entered_otp:
            latest_otp.is_used = True
            latest_otp.save()
            
            staff.is_verified = True
            staff.save()
            
            request.session['staff_id'] = staff.id
            request.session['staff_verified'] = True
            
            django_messages.success(request, 'OTP verified successfully!')
            return redirect('staff_dashboard')
        else:
            django_messages.error(request, 'Invalid OTP. Please try again.')
    
    return render(request, 'staff_messages/verify_otp.html')

# def staff_dashboard(request):
#     if not request.session.get('staff_verified'):
#         return redirect('staff_login')
    
#     staff_id = request.session.get('staff_id')
#     staff = get_object_or_404(Staff, id=staff_id)
    
#     staff_messages = Message.objects.filter(staff=staff).order_by('-created_at')
    
#     context = {
#         'staff': staff,
#         'messages': staff_messages,
#     }
#     return render(request, 'staff_messages/staff_dashboard.html', context)

def staff_dashboard(request):
    if not request.session.get('staff_verified'):
        return redirect('staff_login')
    
    staff_id = request.session.get('staff_id')
    staff = get_object_or_404(Staff, id=staff_id)
    
    staff_messages = Message.objects.filter(staff=staff).order_by('-created_at')
    
    # Calculate statistics
    total_messages = staff_messages.count()
    replied_messages_count = staff_messages.filter(replies__isnull=False).distinct().count()
    
    # Calculate unread count using the new method
    unread_count = 0
    for message in staff_messages:
        if message.has_unread_replies():
            unread_count += 1
    
    pending_count = staff_messages.filter(status='pending').count()
    
    # Add calculated fields to each message for template
    for message in staff_messages:
        message.reply_count = message.replies.count()
        message.has_unread_replies = message.has_unread_replies()
        message.unread_reply_count = message.get_unread_reply_count()
        message.latest_director_reply = message.get_latest_director_reply()
    
    context = {
        'staff': staff,
        'messages': staff_messages,
        'total_messages': total_messages,
        'replied_messages_count': replied_messages_count,
        'unread_count': unread_count,
        'pending_count': pending_count,
    }
    return render(request, 'staff_messages/staff_dashboard.html', context)

def send_message(request):
    if not request.session.get('staff_verified'):
        return redirect('staff_login')
    
    staff_id = request.session.get('staff_id')
    staff = get_object_or_404(Staff, id=staff_id)
    
    if request.method == 'POST':
        subject = request.POST.get('subject')
        content = request.POST.get('content')
        priority = request.POST.get('priority', 'medium')
        
        Message.objects.create(
            staff=staff,
            subject=subject,
            content=content,
            priority=priority
        )
        
        django_messages.success(request, 'Message sent successfully!')
        return redirect('staff_dashboard')
    
    return render(request, 'staff_messages/send_message.html')

def edit_message(request, message_id):
    if not request.session.get('staff_verified'):
        return redirect('staff_login')
    
    staff_id = request.session.get('staff_id')
    message = get_object_or_404(Message, id=message_id, staff_id=staff_id)
    
    if request.method == 'POST':
        message.subject = request.POST.get('subject')
        message.content = request.POST.get('content')
        message.priority = request.POST.get('priority', 'medium')
        message.save()
        
        django_messages.success(request, 'Message updated successfully!')
        return redirect('staff_dashboard')
    
    context = {
        'message': message,
    }
    return render(request, 'staff_messages/edit_message.html', context)

def delete_message(request, message_id):
    if not request.session.get('staff_verified'):
        return redirect('staff_login')
    
    staff_id = request.session.get('staff_id')
    message = get_object_or_404(Message, id=message_id, staff_id=staff_id)
    
    if request.method == 'POST':
        message.delete()
        django_messages.success(request, 'Message deleted successfully!')
        return redirect('staff_dashboard')
    
    context = {
        'message': message,
    }
    return render(request, 'staff_messages/delete_message.html', context)

def staff_message_detail(request, message_id):
    if not request.session.get('staff_verified'):
        return redirect('staff_login')
    
    staff_id = request.session.get('staff_id')
    message = get_object_or_404(Message, id=message_id, staff_id=staff_id)
    
    # MARK MESSAGE AS VIEWED when staff opens it
    message.mark_as_viewed()
    
    # Staff can reply to director
    if request.method == 'POST':
        reply_content = request.POST.get('reply_content')
        if reply_content:
            Reply.objects.create(
                message=message,
                content=reply_content,
                is_from_director=False  # This reply is from staff
            )
            django_messages.success(request, 'Reply sent successfully!')
            return redirect('staff_message_detail', message_id=message_id)
    
    context = {
        'message': message,
        'replies': message.replies.all().order_by('created_at'),
    }
    return render(request, 'staff_messages/staff_message_detail.html', context)

def director_dashboard(request):
    # Simple director authentication
    if request.method == 'POST':
        director_password = request.POST.get('director_password')
        if director_password == 'director123':  # Change this in production
            request.session['is_director'] = True
            return redirect('director_dashboard')
    
    if not request.session.get('is_director'):
        return render(request, 'staff_messages/director_login.html')
    
    # Get filter parameters
    status_filter = request.GET.get('status', 'all')
    priority_filter = request.GET.get('priority', 'all')
    
    # Filter messages
    all_messages = Message.objects.select_related('staff').order_by('-created_at')
    
    if status_filter != 'all':
        all_messages = all_messages.filter(status=status_filter)
    
    if priority_filter != 'all':
        all_messages = all_messages.filter(priority=priority_filter)
    
    # Statistics
    important_messages = Message.objects.filter(status='important')
    pending_messages = Message.objects.filter(status='pending')
    needs_info_messages = Message.objects.filter(status='needs_info')
    shared_with_boss = Message.objects.filter(is_shared_with_boss=True)
    
    context = {
        'all_messages': all_messages,
        'important_messages': important_messages,
        'pending_messages': pending_messages,
        'needs_info_messages': needs_info_messages,
        'shared_with_boss': shared_with_boss,
        'total_messages': all_messages.count(),
        'status_filter': status_filter,
        'priority_filter': priority_filter,
    }
    return render(request, 'staff_messages/director_dashboard.html', context)

def message_detail(request, message_id):
    if not request.session.get('is_director'):
        return redirect('director_login')
    
    message = get_object_or_404(Message, id=message_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        reply_content = request.POST.get('reply_content')
        boss_summary = request.POST.get('boss_summary')
        
        if action == 'mark_important':
            message.status = 'important'
        elif action == 'needs_info':
            message.status = 'needs_info'
            if reply_content:
                Reply.objects.create(
                    message=message,
                    content=reply_content,
                    is_from_director=True
                )
                django_messages.success(request, 'স্টাফকে রিপ্লাই পাঠানো হয়েছে!')
        elif action == 'complete':
            message.status = 'completed'
        elif action == 'share_with_boss':
            message.is_shared_with_boss = True
            if boss_summary:
                message.boss_summary = boss_summary
        elif action == 'remove_from_boss':
            message.is_shared_with_boss = False
        
        message.save()
        django_messages.success(request, 'মেসেজ সফলভাবে আপডেট করা হয়েছে!')
        return redirect('message_detail', message_id=message_id)
    
    context = {
        'message': message,
        'replies': message.replies.all().order_by('created_at'),
    }
    return render(request, 'staff_messages/message_detail.html', context)

def create_boss_update(request):
    if not request.session.get('is_director'):
        return redirect('director_login')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        summary = request.POST.get('summary')
        selected_messages = request.POST.getlist('selected_messages')
        
        boss_update = BossUpdate.objects.create(
            title=title,
            summary=summary
        )
        
        # Add selected messages
        if selected_messages:
            messages = Message.objects.filter(id__in=selected_messages)
            boss_update.included_messages.set(messages)
            
            # Mark messages as shared with boss
            messages.update(is_shared_with_boss=True)
        
        django_messages.success(request, 'Boss update created successfully!')
        return redirect('director_dashboard')
    
    # Get messages that can be included (important ones)
    important_messages = Message.objects.filter(status='important')
    
    context = {
        'important_messages': important_messages,
    }
    return render(request, 'staff_messages/create_boss_update.html', context)

# def boss_dashboard(request):
#     # Simple boss authentication
#     if request.method == 'POST':
#         boss_password = request.POST.get('boss_password')
#         if boss_password == 'boss123':  # Change this in production
#             request.session['is_boss'] = True
#             return redirect('boss_dashboard')
    
#     if not request.session.get('is_boss'):
#         return render(request, 'staff_messages/boss_login.html')
    
#     # Get active boss updates
#     boss_updates = BossUpdate.objects.filter(is_active=True).order_by('-created_at')
    
#     # Get individual shared messages (for backward compatibility)
#     shared_messages = Message.objects.filter(is_shared_with_boss=True).select_related('staff')
    
#     context = {
#         'boss_updates': boss_updates,
#         'shared_messages': shared_messages,
#     }
#     return render(request, 'staff_messages/boss_dashboard.html', context)

from django.utils import timezone
from datetime import datetime, timedelta
from django.db.models import Q

def boss_dashboard(request):
    # Simple boss authentication
    if request.method == 'POST':
        boss_password = request.POST.get('boss_password')
        if boss_password == 'boss123':  # Change this in production
            request.session['is_boss'] = True
            return redirect('boss_dashboard')
    
    if not request.session.get('is_boss'):
        return render(request, 'staff_messages/boss_login.html')
    
    # Get date filter parameters
    filter_type = request.GET.get('filter', 'today')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Calculate date ranges
    today = timezone.now().date()
    yesterday = today - timedelta(days=1)
    
    # Get active boss updates and shared messages
    boss_updates = BossUpdate.objects.filter(is_active=True)
    shared_messages = Message.objects.filter(is_shared_with_boss=True).select_related('staff')
    
    # Apply date filters
    if filter_type == 'today':
        boss_updates = boss_updates.filter(created_at__date=today)
        shared_messages = shared_messages.filter(created_at__date=today)
        current_filter = 'today'
    elif filter_type == 'yesterday':
        boss_updates = boss_updates.filter(created_at__date=yesterday)
        shared_messages = shared_messages.filter(created_at__date=yesterday)
        current_filter = 'yesterday'
    elif filter_type == 'custom' and start_date and end_date:
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            boss_updates = boss_updates.filter(
                created_at__date__gte=start_date_obj,
                created_at__date__lte=end_date_obj
            )
            shared_messages = shared_messages.filter(
                created_at__date__gte=start_date_obj,
                created_at__date__lte=end_date_obj
            )
            current_filter = 'custom'
        except ValueError:
            current_filter = 'all'
    else:
        current_filter = 'all'
    
    # Order by latest first
    boss_updates = boss_updates.order_by('-created_at')
    shared_messages = shared_messages.order_by('-created_at')
    
    # Statistics
    total_updates = boss_updates.count() + shared_messages.count()
    today_count = BossUpdate.objects.filter(created_at__date=today, is_active=True).count() + \
                 Message.objects.filter(is_shared_with_boss=True, created_at__date=today).count()
    yesterday_count = BossUpdate.objects.filter(created_at__date=yesterday, is_active=True).count() + \
                     Message.objects.filter(is_shared_with_boss=True, created_at__date=yesterday).count()
    high_priority_count = Message.objects.filter(
        is_shared_with_boss=True, 
        priority='high'
    ).count()
    
    context = {
        'boss_updates': boss_updates,
        'shared_messages': shared_messages,
        'total_updates': total_updates,
        'today_count': today_count,
        'yesterday_count': yesterday_count,
        'high_priority_count': high_priority_count,
        'current_filter': current_filter,
        'today': today,
        'yesterday': yesterday,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'staff_messages/boss_dashboard.html', context)

def quick_share_with_boss(request, message_id):
    if not request.session.get('is_director'):
        return JsonResponse({'success': False, 'error': 'Not authorized'})
    
    message = get_object_or_404(Message, id=message_id)
    message.is_shared_with_boss = True
    message.save()
    
    return JsonResponse({'success': True})

def quick_remove_from_boss(request, message_id):
    if not request.session.get('is_director'):
        return JsonResponse({'success': False, 'error': 'Not authorized'})
    
    message = get_object_or_404(Message, id=message_id)
    message.is_shared_with_boss = False
    message.save()
    
    return JsonResponse({'success': True})

def edit_boss_summary(request, message_id):
    if not request.session.get('is_director'):
        return JsonResponse({'success': False, 'error': 'Not authorized'})
    
    message = get_object_or_404(Message, id=message_id)
    
    if request.method == 'POST':
        boss_summary = request.POST.get('boss_summary')
        message.boss_summary = boss_summary
        message.is_shared_with_boss = True
        message.save()
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})

def logout(request):
    request.session.flush()
    django_messages.success(request, 'Logged out successfully!')
    return redirect('staff_login')

def mark_all_as_read(request):
    """Mark all messages as read for the current staff"""
    if not request.session.get('staff_verified'):
        return JsonResponse({'success': False, 'error': 'Not authorized'})
    
    staff_id = request.session.get('staff_id')
    staff_messages = Message.objects.filter(staff_id=staff_id)
    
    for message in staff_messages:
        message.mark_as_viewed()
    
    django_messages.success(request, 'All notifications marked as read!')
    return redirect('staff_dashboard')

def mark_message_as_read(request, message_id):
    """Mark a specific message as read"""
    if not request.session.get('staff_verified'):
        return JsonResponse({'success': False, 'error': 'Not authorized'})
    
    staff_id = request.session.get('staff_id')
    message = get_object_or_404(Message, id=message_id, staff_id=staff_id)
    
    message.mark_as_viewed()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    return redirect('staff_dashboard')