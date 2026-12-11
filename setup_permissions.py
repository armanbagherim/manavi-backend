#!/usr/bin/env python
"""
Script to set up permissions and create test users for different groups
Run this script after setting up your database
"""

import os
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "amozesh_manavi.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from core.roles import get_user_permissions, has_permission, setup_roles

User = get_user_model()


def create_test_users():
    """Create test users for each group"""

    # Create Teacher user
    teacher_user, created = User.objects.get_or_create(
        username="teacher_user",
        defaults={
            "email": "teacher@example.com",
            "first_name": "Teacher",
            "last_name": "User",
            "is_staff": True,
        },
    )
    if created:
        teacher_user.set_password("teacher123")
        teacher_user.save()
        teacher_group = Group.objects.get(name="Teacher")
        teacher_user.groups.add(teacher_group)
        print("✅ Created teacher_user (password: teacher123)")
    else:
        print("ℹ️  teacher_user already exists")

    # Create Writer user
    writer_user, created = User.objects.get_or_create(
        username="writer_user",
        defaults={
            "email": "writer@example.com",
            "first_name": "Writer",
            "last_name": "User",
            "is_staff": True,
        },
    )
    if created:
        writer_user.set_password("writer123")
        writer_user.save()
        writer_group = Group.objects.get(name="Writer")
        writer_user.groups.add(writer_group)
        print("✅ Created writer_user (password: writer123)")
    else:
        print("ℹ️  writer_user already exists")

    # Create Operator user
    operator_user, created = User.objects.get_or_create(
        username="operator_user",
        defaults={
            "email": "operator@example.com",
            "first_name": "Operator",
            "last_name": "User",
            "is_staff": True,
        },
    )
    if created:
        operator_user.set_password("operator123")
        operator_user.save()
        operator_group = Group.objects.get(name="Operator")
        operator_user.groups.add(operator_group)
        print("✅ Created operator_user (password: operator123)")
    else:
        print("ℹ️  operator_user already exists")


def test_permissions():
    """Test the permissions for each user"""

    print("\n🔍 Testing Permissions:")
    print("=" * 50)

    users = {
        "teacher_user": User.objects.get(username="teacher_user"),
        "writer_user": User.objects.get(username="writer_user"),
        "operator_user": User.objects.get(username="operator_user"),
    }

    for username, user in users.items():
        print(f"\n👤 {username}:")
        print(f"   Group: {get_user_permissions(user)}")
        print(f"   Can access Teacher sections: {has_permission(user, 'Teacher')}")
        print(f"   Can access Writer sections: {has_permission(user, 'Writer')}")
        print(f"   Can access Operator sections: {has_permission(user, 'Operator')}")

        # Test specific permissions
        print(f"   Can view courses: {user.has_perm('courses.view_course')}")
        print(f"   Can view blog posts: {user.has_perm('blog.view_post')}")


def main():
    print("🚀 Setting up roles and permissions...")

    # Setup roles and permissions
    setup_roles()
    print("\n✅ Roles and permissions set up successfully!")

    # Create test users
    print("\n👥 Creating test users...")
    create_test_users()

    # Test permissions
    test_permissions()

    print("\n🎉 Setup complete!")
    print("\n📝 Test Users Created:")
    print("   - teacher_user (password: teacher123) - Course management only")
    print("   - writer_user (password: writer123) - Blog management only")
    print("   - operator_user (password: operator123) - Moderation only")
    print("\n🔗 Login to admin panel to test the different permissions!")
    print("💡 Superusers have full access to everything")


if __name__ == "__main__":
    main()
