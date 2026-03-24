from rest_framework import serializers
from .models import Note


class NoteSerializer(serializers.ModelSerializer):
    attachment_url = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = [
            'id',
            'title',
            'content',
            'attachment',
            'attachment_url',
            'is_trashed',
            'trashed_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'is_trashed', 'trashed_at', 'created_at', 'updated_at']

    def get_attachment_url(self, obj):
        request = self.context.get('request')
        if obj.attachment and request:
            return request.build_absolute_uri(obj.attachment.url)
        elif obj.attachment:
            return obj.attachment.url
        return None