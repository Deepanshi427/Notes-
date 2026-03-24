import csv
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response

from .models import Note
from .serializers import NoteSerializer


class NoteViewSet(viewsets.ModelViewSet):
    serializer_class = NoteSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        queryset = Note.objects.all()

        trash = self.request.query_params.get('trash')
        if trash == 'true':
            return queryset.filter(is_trashed=True)
        return queryset.filter(is_trashed=False)

    def destroy(self, request, *args, **kwargs):
        """
        Default DELETE = move to trash (soft delete)
        """
        note = self.get_object()
        if note.is_trashed:
            return Response(
                {"message": "Note is already in trash."},
                status=status.HTTP_400_BAD_REQUEST
            )

        note.is_trashed = True
        note.trashed_at = timezone.now()
        note.save()

        return Response(
            {"message": "Note moved to trash successfully."},
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'], url_path='trash')
    def trash_list(self, request):
        notes = Note.objects.filter(is_trashed=True)
        serializer = self.get_serializer(notes, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='restore')
    def restore(self, request, pk=None):
        note = self.get_object()

        if not note.is_trashed:
            return Response(
                {"message": "Note is not in trash."},
                status=status.HTTP_400_BAD_REQUEST
            )

        note.is_trashed = False
        note.trashed_at = None
        note.save()

        return Response(
            {"message": "Note restored successfully."},
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['delete'], url_path='permanent-delete')
    def permanent_delete(self, request, pk=None):
        note = Note.objects.filter(pk=pk).first()

        if not note:
            return Response(
                {"message": "Note not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if note.attachment:
            note.attachment.delete(save=False)

        note.delete()
        return Response(
            {"message": "Note permanently deleted."},
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'], url_path='export-csv')
    def export_csv(self, request):
        notes = Note.objects.filter(is_trashed=False)

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="notes_export.csv"'

        writer = csv.writer(response)
        writer.writerow(['id', 'title', 'content', 'is_trashed', 'created_at', 'updated_at'])

        for note in notes:
            writer.writerow([
                note.id,
                note.title,
                note.content,
                note.is_trashed,
                note.created_at,
                note.updated_at,
            ])

        return response

    @action(detail=False, methods=['post'], url_path='import-csv')
    def import_csv(self, request):
        csv_file = request.FILES.get('file')

        if not csv_file:
            return Response(
                {"message": "No CSV file uploaded."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not csv_file.name.endswith('.csv'):
            return Response(
                {"message": "Only CSV files are allowed."},
                status=status.HTTP_400_BAD_REQUEST
            )

        decoded_file = csv_file.read().decode('utf-8').splitlines()
        reader = csv.DictReader(decoded_file)

        created_count = 0
        errors = []

        for index, row in enumerate(reader, start=1):
            title = row.get('title', '').strip()
            content = row.get('content', '').strip()

            if not title:
                errors.append(f"Row {index}: title is required.")
                continue

            Note.objects.create(
                title=title,
                content=content
            )
            created_count += 1

        return Response(
            {
                "message": "CSV import completed.",
                "created_count": created_count,
                "errors": errors
            },
            status=status.HTTP_200_OK
        )