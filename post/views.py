from django.shortcuts import render

# Create your views here.
# project > post > views.py > post_list_create

from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework import viewsets, mixins
import re
from rest_framework.permissions import IsAdminUser
from rest_framework.decorators import action

from .models import Post, Comment, Tag
from .serializers import PostSerializer, PostListSerializer, CommentSerializer, TagSerializer

from django.shortcuts import get_object_or_404

class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all()
    # serializer_class = PostSerializer

    def get_serializer_class(self):
        if self.action == "list":
            return PostListSerializer
        return PostSerializer

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        post = serializer.instance
        self.handle_tags(post)

        return Response(serializer.data)
    
    def perform_update(self, serializer):
        post = serializer.save()
        post.tags.clear()
        self.handle_tags(post)


    def handle_tags(self,post):
        # import re 추가
        words = re.split(r'[\s,]+', post.content.strip())
        tag_list = []

        for w in words:
            if len(w) > 0:
                if w[0] == '#':
                    tag_list.append(w[1:])
        for t in tag_list:
            tag, _ = Tag.objects.get_or_create(name=t)
            post.tags.add(tag)
        post.save()

    @action(detail=True, methods=["post"])
    def like(self, request, pk=None):
        post = self.get_object()
        post.like += 1
        post.save()
        return Response({"message": "Liked!", "like_count": post.like})
    
    @action(detail=True, methods=["post"])
    def unlike(self, request, pk=None):
        post = self.get_object()
        if post.like > 0:
            post.like -= 1
            post.save()
            return Response({"message": "Unliked!", "like_count": post.like})
        else:
            return Response({"message": "Cannot unlike.", "like_count": post.like})
    
    @action(detail=False, methods=["get"])
    def top_liked(self, request):
        top_posts = Post.objects.order_by("-like")[:3]
        serializer = self.get_serializer(top_posts, many=True)
        return Response(serializer.data)

# 댓글 디테일 조회 수정 삭제
class CommentViewSet(viewsets.GenericViewSet, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer

class PostCommentViewSet(viewsets.GenericViewSet, mixins.ListModelMixin, mixins.CreateModelMixin):
    # queryset = Comment.objects.all()
    serializer_class = CommentSerializer

    def get_queryset(self):
        post = self.kwargs.get("post_id")
        queryset = Comment.objects.filter(post_id=post)
        return queryset
    

    # def list(self, requset,post_id=None):
    #     post = get_object_or_404(Post, id=post_id)
    #     queryset = self.filter_queryset(self.get_queryset().filter(post=post))
    #     serializer = self.get_serializer(queryset, many=True)
    #     return Response(serializer.data)
    
    def create(self, request, post_id=None):
        post = get_object_or_404(Post, id=post_id)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(post=post)
        return Response(serializer.data)

class TagViewSet(viewsets.GenericViewSet, mixins.RetrieveModelMixin):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    lookup_field = "name"
    lookup_url_kwarg = "tags_name"

    def retrieve(self, request, *args, **kwargs):
        tags_name = kwargs.get("tags_name")
        tags = get_object_or_404(Tag, name=tags_name)
        posts = Post.objects.filter(tags=tags)
        serializer = PostSerializer(posts, many=True)
        return Response(serializer.data)

@api_view(['GET', 'POST'])
def comment_read_create(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == 'GET':
        comments = Comment.objects.filter(post=post)
        serializer = CommentSerializer(comments, many=True)
        return Response(data=serializer.data)

    elif request.method == 'POST':
        serializer = CommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(post=post)
        return Response(serializer.data)
    
@api_view(['GET'])
def find_tag(request, tags_name):
    tags = get_object_or_404(Tag, name=tags_name)
    if request.method == 'GET':
        post = Post.objects.filter(tags__in = [tags])
        serializer = PostSerializer(post, many=True)
        return Response(data = serializer.data)
