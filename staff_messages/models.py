from django.db import models
import random
import string
from django.utils import timezone
from datetime import timedelta

class Staff(models.Model):
    mobile_number = models.CharField(max_length=15, unique=True)
    name = models.CharField(max_length=100)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.mobile_number})"

class OTP(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    @classmethod
    def generate_otp(cls):
        return ''.join(random.choices(string.digits, k=6))

class Message(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'নিম্ন'),
        ('medium', 'মধ্যম'),
        ('high', 'উচ্চ'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'রিভিউ বাকি'),
        ('important', 'গুরুত্বপূর্ণ'),
        ('needs_info', 'আরও তথ্য প্রয়োজন'),
        ('completed', 'সম্পন্ন'),
    ]

    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    subject = models.CharField(max_length=200)
    content = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_shared_with_boss = models.BooleanField(default=False)
    boss_summary = models.TextField(blank=True, null=True)
    last_viewed_by_staff = models.DateTimeField(null=True, blank=True)  # New field

    def __str__(self):
        return f"{self.subject} - {self.staff.name}"
    
    def get_latest_director_reply(self):
        """Get the latest reply from director"""
        return self.replies.filter(is_from_director=True).order_by('-created_at').first()
    
    def has_unread_replies(self):
        """Check if there are unread director replies"""
        if not self.last_viewed_by_staff:
            return self.replies.filter(is_from_director=True).exists()
        
        # Check if there are replies after staff last viewed
        unread_replies = self.replies.filter(
            is_from_director=True,
            created_at__gt=self.last_viewed_by_staff
        ).exists()
        return unread_replies
    
    def get_unread_reply_count(self):
        """Get count of unread replies"""
        if not self.last_viewed_by_staff:
            return self.replies.filter(is_from_director=True).count()
        
        return self.replies.filter(
            is_from_director=True,
            created_at__gt=self.last_viewed_by_staff
        ).count()
    
    def mark_as_viewed(self):
        """Mark message as viewed by staff"""
        self.last_viewed_by_staff = timezone.now()
        self.save()

class Reply(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='replies')
    content = models.TextField()
    is_from_director = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Reply to {self.message.subject}"

class BossUpdate(models.Model):
    title = models.CharField(max_length=200)
    summary = models.TextField()
    included_messages = models.ManyToManyField(Message, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title